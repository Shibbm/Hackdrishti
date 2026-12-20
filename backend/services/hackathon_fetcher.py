"""
HackDrishti - Live Hackathon Fetcher
====================================
Fetches REAL, LIVE hackathons from 6 public sources using requests + BeautifulSoup:

  1. Devpost      public JSON API behind devpost.com/hackathons     (HTML fallback)
  2. DoraHacks    public JSON API behind dorahacks.io               (embedded page JSON fallback)
  3. Unstop       public JSON API behind unstop.com/hackathons
  4. HackerEarth  public events JSON feed                           (HTML fallback)
  5. MLH          season events page, BeautifulSoup scrape (JSON-LD / microdata / cards)
  6. Devfolio     public search API                                 (embedded page JSON fallback)

Rules enforced in code:
  - No dummy / fake / hardcoded hackathons. Ever.
  - If a source fails, it is skipped; the other sources still return data.
  - Every item needs a title AND a real sourceUrl, otherwise it is dropped.
  - Ongoing / Upcoming / Ending Soon is decided HERE from real dates.
  - Ended hackathons are filtered out.

Test it without a database:
    python -m services.hackathon_fetcher
"""
from __future__ import annotations

import html
import json
import logging
import os
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Iterable
from urllib.parse import parse_qsl, urlencode, urljoin, urlparse, urlunparse

import requests
from bs4 import BeautifulSoup

log = logging.getLogger("hackdrishti.fetcher")

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
)
TIMEOUT = 20
ENDING_SOON_DAYS = int(os.getenv("ENDING_SOON_DAYS", "3"))
SOURCE_NAMES = ["Devpost", "DoraHacks", "Unstop", "HackerEarth", "MLH", "Devfolio"]
SOURCE_NAMES += ["Meetup", "Official Site"]  # added: hackathons listed only on Meetup / own website


def _session() -> requests.Session:
    s = requests.Session()
    s.headers.update(
        {
            "User-Agent": UA,
            "Accept": "application/json, text/html;q=0.9, */*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
        }
    )
    return s


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #

MONTHS = {m: i for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], start=1)}
MONTHS["sept"] = 9


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def clean_text(v: Any) -> str:
    if v is None:
        return ""
    s = re.sub(r"<[^>]*>", " ", str(v))
    s = html.unescape(s).replace("\xa0", " ")
    return re.sub(r"\s+", " ", s).strip()


def abs_url(u: Any, base: str) -> str | None:
    if not u or not isinstance(u, str) or not u.strip():
        return None
    u = u.strip()
    if u.startswith("//"):
        return "https:" + u
    try:
        out = urljoin(base, u)
        return out if out.startswith("http") else None
    except ValueError:
        return None


def to_date(v: Any) -> datetime | None:
    """Accepts ISO strings, 'YYYY-MM-DD HH:MM:SS+00:00', unix seconds or ms."""
    if v in (None, ""):
        return None
    if isinstance(v, datetime):
        return v if v.tzinfo else v.replace(tzinfo=timezone.utc)
    s = str(v).strip()
    if re.fullmatch(r"\d{9,13}(\.\d+)?", s):
        n = float(s)
        return datetime.fromtimestamp(n / 1000 if n > 1e12 else n, tz=timezone.utc)
    s = s.replace("Z", "+00:00")
    try:
        d = datetime.fromisoformat(s)
    except ValueError:
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


_DATE_RE = re.compile(r"([A-Za-z]{3,9})\.?\s+(\d{1,2})(?:st|nd|rd|th)?(?:,?\s*(\d{4}))?")


def _mk(mon: str, day: str, year: str | int, end_of_day: bool) -> datetime | None:
    mi = MONTHS.get(mon[:4].lower()) or MONTHS.get(mon[:3].lower())
    if not mi:
        return None
    try:
        d = datetime(int(year), mi, int(day), tzinfo=timezone.utc)
    except ValueError:
        return None
    return d.replace(hour=23, minute=59, second=59) if end_of_day else d


def parse_date_range(text: str | None) -> tuple[datetime | None, datetime | None]:
    """
    Parses human date ranges used by Devpost / MLH:
      "Oct 27 - Dec 22, 2026" | "Dec 01, 2026 - Jan 15, 2027" | "Nov 15 - 17, 2026" | "Jun 13–14, 2026"
    Returns (start, end) where end = 23:59:59 UTC of the last day.
    """
    if not text:
        return None, None
    t = clean_text(text).replace("–", "-").replace("—", "-")
    parts = re.split(r"\s+-\s+|-(?=\s*[A-Za-z]{3})|(?<=\d)\s*-\s*(?=\d)", t)
    left = _DATE_RE.search(parts[0]) if parts else None
    right_raw = (parts[1] if len(parts) > 1 else parts[0]).strip()
    right = _DATE_RE.search(right_raw)
    r_mon = r_day = r_year = None
    if right:
        r_mon, r_day, r_year = right.group(1), right.group(2), right.group(3)
    else:
        m = re.match(r"^(\d{1,2})(?:,?\s*(\d{4}))?", right_raw)
        if m and left:
            r_mon, r_day, r_year = left.group(1), m.group(1), m.group(2)
    if not left and not r_mon:
        return None, None

    end_year = r_year or (left.group(3) if left else None) or str(now_utc().year)
    end = _mk(r_mon, r_day, end_year, True) if r_mon else None
    start = None
    if left:
        start = _mk(left.group(1), left.group(2), left.group(3) or end_year, False)
        if start and end and not left.group(3) and start > end:
            start = _mk(left.group(1), left.group(2), int(end_year) - 1, False)
    if not end and start:
        end = start.replace(hour=23, minute=59, second=59)
    return start, end


def format_money(amount: float | int | None, currency: str = "USD") -> str | None:
    try:
        amount = float(amount or 0)
    except (TypeError, ValueError):
        return None
    if amount <= 0:
        return None
    sym = {"USD": "$", "INR": "₹", "EUR": "€", "GBP": "£"}.get(str(currency).upper(), f"{currency} ")
    return f"{sym}{amount:,.0f}"


def compute_status(h: dict, now: datetime | None = None) -> tuple[str, bool]:
    """
    Status decided ONLY from real dates:
      ended      -> deadline < now  (dropped)
      upcoming   -> start > now
      ongoing    -> start <= now <= deadline
      endingSoon -> deadline within ENDING_SOON_DAYS
    """
    now = now or now_utc()
    start = to_date(h.get("startDate"))
    deadline = to_date(h.get("deadline"))
    soon = bool(deadline) and (deadline - now) <= timedelta(days=ENDING_SOON_DAYS)
    if deadline and deadline < now:
        return "ended", False
    if start and start > now:
        return "upcoming", soon
    if not start and not deadline:
        return "unknown", False
    return "ongoing", soon


def pick(obj: dict, keys: Iterable[str]) -> Any:
    for k in keys:
        cur: Any = obj
        for part in k.split("."):
            cur = cur.get(part) if isinstance(cur, dict) else None
            if cur is None:
                break
        if cur not in (None, ""):
            return cur
    return None


def deep_collect(node: Any, predicate: Callable[[dict], bool], out: list, depth: int = 0) -> list:
    """Walks any JSON tree and collects dicts that look like a hackathon."""
    if depth > 14:
        return out
    if isinstance(node, list):
        for n in node:
            deep_collect(n, predicate, out, depth + 1)
    elif isinstance(node, dict):
        try:
            if predicate(node):
                out.append(node)
        except Exception:  # noqa: BLE001 - predicate must never break the walk
            pass
        for v in node.values():
            deep_collect(v, predicate, out, depth + 1)
    return out


def embedded_json(soup: BeautifulSoup) -> list:
    blobs: list = []
    for tag in soup.select('script#__NEXT_DATA__, script[type="application/ld+json"], '
                           'script#__NUXT_DATA__, script[type="application/json"]'):
        try:
            blobs.append(json.loads(tag.string or tag.get_text()))
        except (ValueError, TypeError):
            pass
    for tag in soup.select("[data-page]"):
        try:
            blobs.append(json.loads(tag["data-page"]))
        except (ValueError, TypeError, KeyError):
            pass
    return blobs


def get_soup(s: requests.Session, url: str) -> BeautifulSoup:
    r = s.get(url, timeout=TIMEOUT, headers={"Accept": "text/html,application/xhtml+xml"})
    r.raise_for_status()
    return BeautifulSoup(r.text, "lxml")


def _txt(el) -> str:
    return clean_text(el.get_text(" ")) if el else ""


# --------------------------------------------------------------------------- #
# 1. DEVPOST
# --------------------------------------------------------------------------- #

def map_devpost(x: dict) -> dict:
    start, end = parse_date_range(x.get("submission_period_dates"))
    loc = (x.get("displayed_location") or {}).get("location") or ""
    prize = clean_text(re.sub(r"<[^>]*>", "", str(x.get("prize_amount") or "")))
    return {
        "externalId": f"devpost-{x.get('id')}",
        "title": x.get("title"),
        "organizer": x.get("organization_name"),
        "prize": prize or None,
        "startDate": start,
        "deadline": end,
        "mode": "Online" if re.search(r"online", loc, re.I) else "Offline",
        "location": loc or None,
        "sourceUrl": abs_url(x.get("url"), "https://devpost.com"),
        "image": abs_url(x.get("thumbnail_url"), "https://devpost.com"),
        "themes": [t.get("name") for t in x.get("themes") or [] if isinstance(t, dict)],
        "participants": x.get("registrations_count"),
        "_openState": x.get("open_state"),
    }


def fetch_devpost(s: requests.Session) -> list[dict]:
    items: list[dict] = []
    try:
        for page in range(1, 16):
            r = s.get(
                f"https://devpost.com/api/hackathons?status[]=open&status[]=upcoming&page={page}",
                timeout=TIMEOUT,
                headers={"Accept": "application/json", "Referer": "https://devpost.com/hackathons"},
            )
            r.raise_for_status()
            data = r.json()
            lst = data.get("hackathons") or []
            items += [map_devpost(x) for x in lst]
            meta = data.get("meta") or {}
            total, per = meta.get("total_count") or 0, meta.get("per_page") or len(lst) or 9
            if not lst or page * per >= total:
                break
        if items:
            return items
    except Exception as e:  # noqa: BLE001
        log.warning("[devpost] API failed, trying HTML: %s", e)

    soup = get_soup(s, "https://devpost.com/hackathons?status[]=open&status[]=upcoming")
    for el in soup.select(".hackathon-tile, .challenge-listing"):
        a = el.find("a", href=True)
        start, end = parse_date_range(_txt(el.select_one(".submission-period, .dates")))
        img = el.find("img")
        items.append({
            "title": _txt(el.select_one("h3, .title")),
            "sourceUrl": abs_url(a["href"] if a else None, "https://devpost.com"),
            "prize": _txt(el.select_one(".prize-amount, .prizes")),
            "startDate": start,
            "deadline": end,
            "location": _txt(el.select_one(".info span, .location")),
            "mode": "Online" if re.search(r"online", el.get_text(), re.I) else "Offline",
            "image": abs_url(img.get("src") if img else None, "https://devpost.com"),
            "organizer": _txt(el.select_one(".host-label, .host")),
        })
    return items


# --------------------------------------------------------------------------- #
# 2. DORAHACKS
# --------------------------------------------------------------------------- #

def _looks_like_dora(o: dict) -> bool:
    return bool((o.get("title") or o.get("name")) and (o.get("uname") or o.get("slug") or o.get("id"))
                and (o.get("end_time") or o.get("endTime") or o.get("submission_end_time")
                     or o.get("end_at") or o.get("deadline")))


def map_dora(o: dict) -> dict:
    slug = o.get("uname") or o.get("slug") or o.get("id")
    venue = pick(o, ["venue_name", "venue", "location", "city"])
    venue = venue if isinstance(venue, str) else None
    is_online = pick(o, ["is_online", "online", "isOnline"])
    prize_val = pick(o, ["total_prize", "prize_pool", "total_bonus", "bonus", "prize"])
    currency = pick(o, ["prize_currency", "currency", "token"]) or "USD"
    tags = o.get("tags") or o.get("tracks") or []
    return {
        "externalId": f"dorahacks-{o.get('id') or slug}",
        "title": o.get("title") or o.get("name"),
        "organizer": pick(o, ["host_name", "organizer", "sponsor_name", "org.name"]),
        "prize": format_money(prize_val, currency) if isinstance(prize_val, (int, float)) else clean_text(prize_val),
        "startDate": to_date(pick(o, ["start_time", "startTime", "start_at", "begin_time"])),
        "deadline": to_date(pick(o, ["submission_end_time", "end_time", "endTime", "end_at", "deadline"])),
        "mode": "Online" if (is_online is True or re.search(r"online|virtual", venue or "", re.I) or not venue) else "Offline",
        "location": venue or ("Online" if is_online else None),
        "sourceUrl": f"https://dorahacks.io/hackathon/{slug}",
        "image": abs_url(pick(o, ["image", "banner", "logo", "cover", "image_url", "logo_url"]), "https://dorahacks.io"),
        "themes": [t if isinstance(t, str) else (t.get("name") or t.get("title")) for t in tags if t],
        "participants": pick(o, ["hacker_count", "participants", "participant_count"]),
        "description": pick(o, ["tagline", "short_desc", "description"]),
    }


def fetch_dorahacks(s: requests.Session) -> list[dict]:
    found: list[dict] = []
    for url in (
        "https://dorahacks.io/api/hackathon/?page=1&page_size=50&status=ongoing",
        "https://dorahacks.io/api/hackathon/?page=1&page_size=50&status=upcoming",
        "https://dorahacks.io/api/hackathon/list/?page=1&page_size=50",
    ):
        try:
            r = s.get(url, timeout=TIMEOUT, headers={"Accept": "application/json", "Referer": "https://dorahacks.io/hackathon"})
            r.raise_for_status()
            deep_collect(r.json(), _looks_like_dora, found)
        except Exception as e:  # noqa: BLE001
            log.warning("[dorahacks] %s -> %s", url, e)
    if not found:
        for page in ("https://dorahacks.io/hackathon", "https://dorahacks.io/buidl"):
            try:
                for blob in embedded_json(get_soup(s, page)):
                    deep_collect(blob, _looks_like_dora, found)
                if found:
                    break
            except Exception as e:  # noqa: BLE001
                log.warning("[dorahacks] page %s -> %s", page, e)
    return [map_dora(o) for o in found]


# --------------------------------------------------------------------------- #
# 3. UNSTOP
# --------------------------------------------------------------------------- #

def map_unstop(o: dict) -> dict:
    prizes = o.get("prizes") or []
    cash = sum(float(p.get("cash") or 0) for p in prizes if isinstance(p, dict))
    currency = next((p.get("currencyCode") for p in prizes if isinstance(p, dict) and p.get("currencyCode")), "INR")
    addr = o.get("address_with_country_logo") or {}
    country = addr.get("country")
    country = country.get("name") if isinstance(country, dict) else country
    region = str(o.get("region") or "").lower()
    regn = o.get("regnRequirements") or {}
    loc = ", ".join(x for x in (addr.get("city"), addr.get("state"), country) if isinstance(x, str) and x)
    return {
        "externalId": f"unstop-{o.get('id')}",
        "title": o.get("title"),
        "organizer": (o.get("organisation") or {}).get("name"),
        "prize": format_money(cash, currency) if cash else None,
        "startDate": to_date(regn.get("start_regn_dt")) or to_date(o.get("start_date")),
        "deadline": to_date(regn.get("end_regn_dt")) or to_date(o.get("end_date")),
        "mode": {"online": "Online", "offline": "Offline"}.get(region, "Hybrid" if region else None),
        "location": loc or ("Online" if region == "online" else None),
        "sourceUrl": o.get("seo_url") or abs_url(o.get("public_url"), "https://unstop.com/"),
        "image": o.get("logoUrl2") or o.get("logoUrl") or (o.get("organisation") or {}).get("logoUrl2"),
        "themes": [t.get("name") or t.get("skill") for t in (o.get("required_skills") or []) if isinstance(t, dict)],
        "participants": o.get("registerCount"),
    }


def fetch_unstop(s: requests.Session) -> list[dict]:
    items: list[dict] = []
    for page in range(1, 7):
        r = s.get(
            "https://unstop.com/api/public/opportunity/search-result",
            params={"opportunity": "hackathons", "page": page, "per_page": 30, "oppstatus": "open"},
            headers={"Accept": "application/json", "Referer": "https://unstop.com/hackathons"},
            timeout=TIMEOUT,
        )
        r.raise_for_status()
        data = (r.json() or {}).get("data") or {}
        lst = data.get("data") or []
        items += [map_unstop(o) for o in lst]
        if not lst or not data.get("next_page_url"):
            break
    return items


# --------------------------------------------------------------------------- #
# 4. HACKEREARTH
# --------------------------------------------------------------------------- #

def fetch_hackerearth(s: requests.Session) -> list[dict]:
    try:
        r = s.get("https://www.hackerearth.com/chrome-extension/events/", timeout=TIMEOUT, headers={"Accept": "application/json"})
        r.raise_for_status()
        lst = [e for e in (r.json().get("response") or [])
               if re.search(r"hackathon", e.get("challenge_type") or "", re.I) or "/hackathon/" in (e.get("url") or "")]
        if lst:
            return [{
                "externalId": f"hackerearth-{e.get('url')}",
                "title": e.get("title"),
                "organizer": "College event" if e.get("college") else "HackerEarth",
                "startDate": to_date(e.get("start_utc_tz")),
                "deadline": to_date(e.get("end_utc_tz")),
                "mode": "Online",
                "location": "Online",
                "sourceUrl": e.get("url"),
                "image": e.get("cover_image") or e.get("thumbnail"),
                "description": e.get("description"),
            } for e in lst]
    except Exception as e:  # noqa: BLE001
        log.warning("[hackerearth] feed failed, trying HTML: %s", e)

    soup = get_soup(s, "https://www.hackerearth.com/challenges/hackathon/")
    items = []
    for el in soup.select(".challenge-card-modern, .challenge-card"):
        a = el if el.name == "a" else el.find("a", href=True)
        img_el = el.select_one(".event-image")
        style_url = re.search(r"url\(['\"]?([^'\")]+)", (img_el.get("style") if img_el else "") or "")
        img = el.find("img")
        start_el, end_el = el.select_one("[data-start-time]"), el.select_one("[data-end-time]")
        items.append({
            "title": _txt(el.select_one(".challenge-list-title, .challenge-name")),
            "sourceUrl": abs_url(a.get("href") if a else None, "https://www.hackerearth.com"),
            "image": abs_url((style_url.group(1) if style_url else None) or (img.get("src") if img else None),
                             "https://www.hackerearth.com"),
            "startDate": to_date(start_el.get("data-start-time") if start_el else None),
            "deadline": to_date(end_el.get("data-end-time") if end_el else None),
            "mode": "Online",
            "location": "Online",
        })
    return items


# --------------------------------------------------------------------------- #
# 5. MLH
# --------------------------------------------------------------------------- #

def current_mlh_season(now: datetime | None = None) -> int:
    """MLH seasons run ~Aug -> Jul and are named after the year they end in."""
    now = now or now_utc()
    return now.year + 1 if now.month >= 7 else now.year


def _strip_utm(url: str | None) -> str | None:
    if not url:
        return url
    p = urlparse(url)
    q = [(k, v) for k, v in parse_qsl(p.query) if not k.startswith("utm_")]
    return urlunparse(p._replace(query=urlencode(q)))


def _looks_like_mlh_event(o: dict) -> bool:
    return o.get("@type") == "Event" or bool(
        o.get("name") and (o.get("startDate") or o.get("starts_at") or o.get("start_date"))
        and (o.get("url") or o.get("website_url") or o.get("slug")))


def fetch_mlh(s: requests.Session) -> list[dict]:
    season = current_mlh_season()
    seasons = list(dict.fromkeys([season, season - 1, now_utc().year]))
    items: list[dict] = []
    for yr in seasons:
        soup = None
        for host in ("https://www.mlh.com", "https://mlh.io"):
            try:
                soup = get_soup(s, f"{host}/seasons/{yr}/events")
                break
            except Exception as e:  # noqa: BLE001
                log.warning("[mlh] %s season %s -> %s", host, yr, e)
        if soup is None:
            continue

        # (a) JSON-LD / embedded JSON events
        evs: list[dict] = []
        for blob in embedded_json(soup):
            deep_collect(blob, _looks_like_mlh_event, evs)
        for o in evs:
            loc_obj = o.get("location")
            if isinstance(loc_obj, dict) and isinstance(loc_obj.get("address"), dict):
                a = loc_obj["address"]
                loc = ", ".join(x for x in (a.get("addressLocality"), a.get("addressRegion")) if x)
            elif isinstance(loc_obj, dict):
                loc = clean_text(loc_obj.get("name"))
            else:
                loc = clean_text(loc_obj or ", ".join(x for x in (o.get("city"), o.get("state")) if x))
            fmt = str(o.get("eventAttendanceMode") or o.get("format_type") or o.get("format") or "").lower()
            image = o.get("image")
            image = image.get("url") if isinstance(image, dict) else image
            items.append({
                "externalId": f"mlh-{o.get('id') or o.get('slug') or o.get('url') or o.get('name')}",
                "title": o.get("name"),
                "organizer": "Major League Hacking",
                "startDate": to_date(o.get("startDate") or o.get("starts_at") or o.get("start_date")),
                "deadline": to_date(o.get("endDate") or o.get("ends_at") or o.get("end_date")),
                "mode": "Online" if re.search(r"online|digital|virtual", fmt) else "Hybrid" if re.search(r"mixed|hybrid", fmt) else "Offline",
                "location": loc or None,
                "sourceUrl": abs_url(o.get("url") or o.get("website_url"), "https://www.mlh.com"),
                "image": abs_url(image or o.get("background_url") or o.get("logo_url"), "https://www.mlh.com"),
            })
        if evs:
            continue

        # (b) Legacy microdata cards
        before = len(items)
        for el in soup.select(".event, .event-wrapper"):
            sd = el.select_one('[itemprop="startDate"]')
            ed = el.select_one('[itemprop="endDate"]')
            if sd and sd.get("content"):
                start = to_date(sd.get("content"))
                end = to_date(ed.get("content")) if ed else None
                end = end + timedelta(hours=23, minutes=59, seconds=59) if end and end.hour == 0 else end
            else:
                start, end = parse_date_range(_txt(el.select_one(".event-date")))
            hybrid = _txt(el.select_one(".event-hybrid-notes"))
            a = el.find("a", href=True)
            img = el.select_one(".image-wrap img") or el.find("img")
            items.append({
                "title": _txt(el.select_one('[itemprop="name"], .event-name')),
                "organizer": "Major League Hacking",
                "startDate": start,
                "deadline": end,
                "mode": "Online" if re.search(r"digital|online", hybrid, re.I) else "Hybrid" if re.search(r"hybrid", hybrid, re.I) else "Offline",
                "location": ", ".join(x for x in (_txt(el.select_one('[itemprop="addressLocality"]')),
                                                  _txt(el.select_one('[itemprop="addressRegion"]'))) if x),
                "sourceUrl": abs_url(a["href"] if a else None, "https://www.mlh.com"),
                "image": abs_url(img.get("src") if img else None, "https://www.mlh.com"),
            })
        if len(items) > before:
            continue

        # (c) Current card layout: any link card that contains a date range
        rng = re.compile(r"([A-Z][a-z]{2}\s+\d{1,2}\s*[-–]\s*(?:[A-Z][a-z]{2}\s+)?\d{1,2},\s*\d{4})")
        for a in soup.find_all("a", href=True):
            txt = _txt(a)
            m = rng.search(txt)
            if not m:
                continue
            start, end = parse_date_range(m.group(1))
            heading = a.find(["h2", "h3", "h4"])
            title = _txt(heading) or txt.split(m.group(1))[0]
            fmt = "Online" if re.search(r"digital", txt, re.I) else "Hybrid" if re.search(r"hybrid", txt, re.I) else "Offline"
            after = txt[m.end():]
            loc_m = re.match(r"^\s*([^|]+?)\s*(In-Person|Digital|Hybrid|$)", after, re.I)
            img = a.find("img")
            items.append({
                "title": title,
                "organizer": "Major League Hacking",
                "startDate": start,
                "deadline": end,
                "mode": fmt,
                "location": "Online" if fmt == "Online" else (loc_m.group(1) if loc_m else None),
                "sourceUrl": abs_url(a["href"], "https://www.mlh.com"),
                "image": abs_url(img.get("src") if img else None, "https://www.mlh.com"),
            })
    for i in items:
        i["sourceUrl"] = _strip_utm(i.get("sourceUrl"))
    return items


# --------------------------------------------------------------------------- #
# 6. DEVFOLIO
# --------------------------------------------------------------------------- #

def _looks_like_devfolio(o: dict) -> bool:
    return bool(o.get("slug") and o.get("name") and (o.get("starts_at") or o.get("ends_at")))


def map_devfolio(o: dict) -> dict:
    st = o.get("hackathon_setting") or o.get("settings") or {}
    city = ", ".join(x for x in (o.get("city"), o.get("state"), o.get("country")) if isinstance(x, str) and x) or o.get("location")
    prizes = o.get("prizes") or []
    total = sum(float(p.get("amount") or 0) for p in prizes if isinstance(p, dict))
    themes = []
    for t in o.get("themes") or []:
        if isinstance(t, dict):
            themes.append((t.get("theme") or {}).get("name") if t.get("theme") else t.get("name"))
    return {
        "externalId": f"devfolio-{o.get('uuid') or o.get('slug')}",
        "title": o.get("name"),
        "organizer": (o.get("organization") or {}).get("name") if isinstance(o.get("organization"), dict) else None,
        "prize": format_money(total, (prizes[0] or {}).get("currency") or "INR") if total else None,
        # Students can join until registrations close
        "startDate": to_date(st.get("reg_starts_at")) or to_date(o.get("starts_at")),
        "deadline": to_date(st.get("reg_ends_at")) or to_date(o.get("ends_at")),
        "mode": "Online" if o.get("is_online") else "Offline",
        "location": "Online" if o.get("is_online") else (city or None),
        "sourceUrl": st.get("site") or f"https://{o.get('slug')}.devfolio.co/",
        "image": o.get("cover_img") or st.get("logo"),
        "themes": [t for t in themes if t],
        "participants": o.get("participants_count"),
        "description": o.get("tagline") or o.get("desc"),
    }


def fetch_devfolio(s: requests.Session) -> list[dict]:
    found: list[dict] = []
    for typ in ("application_open", "upcoming"):
        try:
            r = s.post(
                "https://api.devfolio.co/api/search/hackathons",
                json={"type": typ, "from": 0, "size": 100},
                headers={"Accept": "application/json", "Origin": "https://devfolio.co", "Referer": "https://devfolio.co/"},
                timeout=TIMEOUT,
            )
            r.raise_for_status()
            for h in ((r.json() or {}).get("hits") or {}).get("hits") or []:
                found.append(h.get("_source") or h)
        except Exception as e:  # noqa: BLE001
            log.warning("[devfolio] search(%s) -> %s", typ, e)
    if not found:
        for blob in embedded_json(get_soup(s, "https://devfolio.co/hackathons")):
            deep_collect(blob, _looks_like_devfolio, found)
    return [map_devfolio(o) for o in found]


# --------------------------------------------------------------------------- #
# 7. MEETUP + 8. OFFICIAL SITES (added: hackathons that are NOT on Unstop /
#    Devpost / Devfolio etc., e.g. ones listed only on Meetup or on the
#    organiser's own website). Both read real schema.org Event data that these
#    pages publish (JSON-LD / Next.js page JSON). Nothing is hardcoded.
#
#    .env (all optional):
#      MEETUP_KEYWORDS=hackathon,hack            words searched on meetup.com
#      EXTRA_HACKATHON_URLS=https://www.meetup.com/<group>/events/<id>/,https://site/event
#          exact event pages to always track (Meetup event pages or official
#          sites that publish schema.org Event data)
# --------------------------------------------------------------------------- #

HACK_WORDS = re.compile(r"hack|buildathon|codeathon|vibe\s*code|ideathon", re.I)


def _env_list(name: str, default: str = "") -> list[str]:
    return [x.strip() for x in os.getenv(name, default).split(",") if x.strip()]


def _is_ld_event(o: dict) -> bool:
    t = o.get("@type")
    types = t if isinstance(t, list) else [t]
    return any(isinstance(x, str) and x.lower().endswith("event") for x in types) and bool(o.get("name"))


def _is_meetup_event(o: dict) -> bool:
    return o.get("__typename") == "Event" and bool(o.get("title")) and bool(o.get("eventUrl") or o.get("id"))


def _ld_mode(o: dict) -> str | None:
    m = str(o.get("eventAttendanceMode") or "").lower()
    if "mixed" in m:
        return "Hybrid"
    if "online" in m:
        return "Online"
    if "offline" in m:
        return "Offline"
    loc = o.get("location")
    locs = loc if isinstance(loc, list) else [loc]
    if any(isinstance(x, dict) and x.get("@type") == "VirtualLocation" for x in locs):
        return "Online"
    return None


def _ld_location(o: dict) -> str | None:
    loc = o.get("location")
    for x in (loc if isinstance(loc, list) else [loc]):
        if isinstance(x, str):
            return x
        if isinstance(x, dict):
            if x.get("@type") == "VirtualLocation":
                return "Online"
            addr = x.get("address")
            if isinstance(addr, dict):
                parts = [addr.get("addressLocality"), addr.get("addressRegion"), addr.get("addressCountry")]
                parts = [p if isinstance(p, str) else (p or {}).get("name") for p in parts]
                txt = ", ".join(p for p in parts if p)
                if txt:
                    return txt
            if x.get("name"):
                return x.get("name")
    return None


def _ld_prize(o: dict) -> str | None:
    # schema.org has no prize field; some organisers put it in "award"
    award = o.get("award")
    return clean_text(award) if isinstance(award, str) else None


def map_ld_event(o: dict, page_url: str, prefix: str) -> dict:
    url = abs_url(o.get("url"), page_url) or page_url
    org = o.get("organizer")
    if isinstance(org, list):
        org = org[0] if org else None
    image = o.get("image")
    if isinstance(image, list):
        image = image[0] if image else None
    if isinstance(image, dict):
        image = image.get("url")
    mode = _ld_mode(o)
    return {
        "externalId": f"{prefix}-{_strip_utm(url) or url}",
        "title": o.get("name"),
        "organizer": org.get("name") if isinstance(org, dict) else org,
        "prize": _ld_prize(o),
        "startDate": to_date(o.get("startDate")),
        "deadline": to_date(o.get("endDate")) or to_date(o.get("startDate")),
        "mode": mode,
        "location": "Online" if mode == "Online" else _ld_location(o),
        "sourceUrl": _strip_utm(url) or url,
        "image": image if isinstance(image, str) else None,
        "themes": [],
        "description": o.get("description"),
    }


def map_meetup_event(o: dict) -> dict:
    url = o.get("eventUrl") or f"https://www.meetup.com/events/{o.get('id')}/"
    group = o.get("group") if isinstance(o.get("group"), dict) else {}
    venue = o.get("venue") if isinstance(o.get("venue"), dict) else {}
    online = bool(o.get("isOnline")) or str(o.get("eventType") or "").upper() == "ONLINE"
    photo = o.get("featuredEventPhoto") or o.get("displayPhoto") or {}
    return {
        "externalId": f"meetup-{o.get('id') or url}",
        "title": o.get("title"),
        "organizer": group.get("name"),
        "prize": None,
        "startDate": to_date(o.get("dateTime")),
        "deadline": to_date(o.get("endTime")) or to_date(o.get("dateTime")),
        "mode": "Online" if online else "Offline",
        "location": "Online" if online else (", ".join(x for x in (venue.get("city"), venue.get("country")) if x) or None),
        "sourceUrl": _strip_utm(url) or url,
        "image": photo.get("highResUrl") or photo.get("baseUrl") if isinstance(photo, dict) else None,
        "themes": [],
        "participants": (o.get("going") or {}).get("totalCount") if isinstance(o.get("going"), dict) else o.get("going"),
        "description": o.get("description"),
    }


def _events_from_page(s: requests.Session, url: str, prefix: str) -> list[dict]:
    soup = get_soup(s, url)
    ld: list[dict] = []
    mu: list[dict] = []
    for blob in embedded_json(soup):
        deep_collect(blob, _is_ld_event, ld)
        deep_collect(blob, _is_meetup_event, mu)
    out = [map_ld_event(o, url, prefix) for o in ld]
    out += [map_meetup_event(o) for o in mu]
    return out


def fetch_meetup(s: requests.Session) -> list[dict]:
    found: list[dict] = []
    for kw in _env_list("MEETUP_KEYWORDS", "hackathon,hack"):
        for extra in ("", "&eventType=online"):
            url = f"https://www.meetup.com/find/?keywords={requests.utils.quote(kw)}&source=EVENTS{extra}"
            try:
                found += _events_from_page(s, url, "meetup")
            except Exception as e:  # noqa: BLE001
                log.warning("[meetup] %s -> %s", url, e)
    # Exact Meetup event pages from EXTRA_HACKATHON_URLS (search may skip already-started events)
    for url in _env_list("EXTRA_HACKATHON_URLS"):
        if "meetup.com" in url:
            try:
                found += _events_from_page(s, url, "meetup")
            except Exception as e:  # noqa: BLE001
                log.warning("[meetup] %s -> %s", url, e)
    # keep only hackathon-like events
    return [h for h in found if HACK_WORDS.search(str(h.get("title") or ""))]


def fetch_official_sites(s: requests.Session) -> list[dict]:
    """Organiser websites listed in EXTRA_HACKATHON_URLS (non-Meetup) that publish schema.org Event data."""
    found: list[dict] = []
    for url in _env_list("EXTRA_HACKATHON_URLS"):
        if "meetup.com" in url:
            continue
        try:
            found += _events_from_page(s, url, "official")
        except Exception as e:  # noqa: BLE001
            log.warning("[official] %s -> %s", url, e)
    return [h for h in found if HACK_WORDS.search(str(h.get("title") or ""))]


# --------------------------------------------------------------------------- #
# Orchestrator
# --------------------------------------------------------------------------- #

SOURCES: dict[str, Callable[[requests.Session], list[dict]]] = {
    "Devpost": fetch_devpost,
    "DoraHacks": fetch_dorahacks,
    "Unstop": fetch_unstop,
    "HackerEarth": fetch_hackerearth,
    "MLH": fetch_mlh,
    "Devfolio": fetch_devfolio,
    "Meetup": fetch_meetup,
    "Official Site": fetch_official_sites,
}


def finalize(raw: dict, source: str) -> dict | None:
    title = clean_text(raw.get("title"))
    url = raw.get("sourceUrl")
    if not title or not url or not re.match(r"^https?://", str(url)):
        return None
    try:
        participants = int(raw.get("participants") or 0) or None
    except (TypeError, ValueError):
        participants = None
    return {
        "externalId": str(raw.get("externalId") or url),
        "source": source,
        "title": title,
        "organizer": clean_text(raw.get("organizer")) or None,
        "prize": clean_text(raw.get("prize")) or None,
        "startDate": to_date(raw.get("startDate")),
        "deadline": to_date(raw.get("deadline")),
        "mode": raw.get("mode"),
        "location": clean_text(raw.get("location")) or None,
        "sourceUrl": url,
        "image": raw.get("image") or None,
        "themes": [clean_text(t) for t in (raw.get("themes") or []) if t][:8],
        "participants": participants,
        "description": clean_text(raw.get("description"))[:600] or None,
    }


def _run_source(name: str) -> list[dict]:
    with _session() as s:
        return SOURCES[name](s)


def fetch_all_live_hackathons() -> dict:
    """
    Fetches all 6 sources in parallel. A failing source never breaks the rest.
    Returns {"hackathons": [...], "report": {source: {ok, count, fetched, error}}, "fetchedAt": dt}
    """
    now = now_utc()
    report: dict[str, dict] = {}
    results: dict[str, list[dict] | Exception] = {}

    with ThreadPoolExecutor(max_workers=len(SOURCES)) as pool:
        futures = {name: pool.submit(_run_source, name) for name in SOURCES}
        for name, fut in futures.items():
            try:
                results[name] = fut.result(timeout=180)
            except Exception as e:  # noqa: BLE001
                results[name] = e

    all_items: list[dict] = []
    seen: set[str] = set()
    for source in SOURCE_NAMES:
        res = results.get(source)
        if isinstance(res, Exception):
            report[source] = {"ok": False, "count": 0, "fetched": 0, "error": str(res)[:300]}
            log.warning("[fetcher] %s FAILED: %s", source, res)
            continue
        if not res:
            # Blocked / layout changed / genuinely empty: keep old real data in DB.
            report[source] = {"ok": False, "count": 0, "fetched": 0, "error": "No data returned"}
            log.warning("[fetcher] %s: no data returned", source)
            continue
        kept = 0
        for raw in res:
            h = finalize(raw, source)
            if not h:
                continue
            key = f"{h['title'].lower()}|{h['sourceUrl'].rstrip('/').lower()}"
            if key in seen:
                continue
            status, soon = compute_status(h, now)
            if status == "ended":
                continue
            # 'unknown' (no dates) only allowed if the source itself says it's open
            if status == "unknown" and raw.get("_openState") != "open":
                continue
            seen.add(key)
            h["status"] = "ongoing" if status == "unknown" else status
            h["endingSoon"] = soon
            all_items.append(h)
            kept += 1
        report[source] = {"ok": True, "count": kept, "fetched": len(res)}
        log.info("[fetcher] %s: %d live (of %d fetched)", source, kept, len(res))

    far = datetime.max.replace(tzinfo=timezone.utc)
    all_items.sort(key=lambda h: h["deadline"] or far)
    return {"hackathons": all_items, "report": report, "fetchedAt": now}


# --------------------------------------------------------------------------- #
# CLI:  python -m services.hackathon_fetcher
# --------------------------------------------------------------------------- #

if __name__ == "__main__":
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        pass
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    result = fetch_all_live_hackathons()
    print("\nSOURCE REPORT")
    for name, r in result["report"].items():
        state = "OK  " if r["ok"] else "FAIL"
        print(f"  {state} {name:<12} live={r['count']:<4} fetched={r.get('fetched', 0):<4} {r.get('error', '')}")
    print("\nFIRST 25 LIVE HACKATHONS")
    for h in result["hackathons"][:25]:
        dl = h["deadline"].strftime("%Y-%m-%d") if h["deadline"] else "-"
        flag = " (ending soon)" if h["endingSoon"] else ""
        print(f"  [{h['source']:<11}] {h['status']:<8} {dl}  {h['title'][:55]}{flag}")
        print(f"               {h['sourceUrl']}")
    print(f"\nTotal live: {len(result['hackathons'])}")
    if not result["hackathons"]:
        print("No Live Hackathons Found")
