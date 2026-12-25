"""
HackDrishti - Live Internship Fetcher
=====================================
Fetches REAL, LIVE internships with requests + BeautifulSoup:

  1. Unstop        public JSON API behind unstop.com/internships
  2. Cutshort      cutshort.io/jobs/internship-jobs (JSON embedded in the page, read with BeautifulSoup)
  3. GitHub lists  raw README.md parsed line by line:
       - India-Tech-Internships    (github.com/iitian-vibes/India-Tech-Internships, CC BY 4.0)
       - Summer-2026-Internships   (github.com/SimplifyJobs/Summer2026-Internships, India / remote rows)
       - GullyHire India list      (github.com/Paulie-Aditya/india-internships-and-fresher-jobs)
  4. Internshala   BACKUP only: used when Unstop or Cutshort fails, or too few results came in

Rules enforced in code:
  - No dummy / fake / hardcoded internships. Ever.
  - If a source fails it is skipped; the other sources still return data.
  - Every item needs a title, a company AND the original apply_link, otherwise it is dropped.
  - Unknown values stay unknown ("Not disclosed", "Not specified", None). They are never guessed.
  - Internships whose apply_by has passed are dropped.

Test it without a database:
    python -m services.internship_fetcher
"""
from __future__ import annotations

import hashlib
import logging
import os
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from typing import Any, Callable
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

import requests
from bs4 import BeautifulSoup

from services.hackathon_fetcher import (
    MONTHS, TIMEOUT, _session, abs_url, clean_text, deep_collect, embedded_json, get_soup, now_utc, pick, to_date,
)

log = logging.getLogger("hackdrishti.internships")

IST = timezone(timedelta(hours=5, minutes=30))
CLOSING_SOON_DAYS = 7
MIN_INTERNSHIPS = int(os.getenv("INTERNSHIP_MIN_RESULTS", "40"))        # below this, Internshala backup runs
GULLYHIRE_MAX = int(os.getenv("INTERNSHIP_GITHUB_MAX", "250"))          # newest rows taken from the biggest list
UNSTOP_PAGES = int(os.getenv("INTERNSHIP_UNSTOP_PAGES", "25"))

DOMAINS = ["Software Dev", "Web Dev", "AI/ML", "Data Science", "Cyber Security", "UI/UX Design",
           "Marketing/Business/HR", "Core/Electronics", "Research/Govt"]

UNSTOP, CUTSHORT, INTERNSHALA = "Unstop", "Cutshort", "Internshala"
GH_INDIA, GH_SUMMER, GH_GULLY = "India-Tech-Internships", "Summer-2026-Internships", "GullyHire"
MAIN_SOURCES = [GH_INDIA, GH_SUMMER, UNSTOP, CUTSHORT, GH_GULLY]
BACKUP_SOURCE = INTERNSHALA
SOURCE_NAMES = MAIN_SOURCES + [BACKUP_SOURCE]


# --------------------------------------------------------------------------- #
# Domain, skills, stipend, dates, work mode
# --------------------------------------------------------------------------- #

def _rx(words: str) -> re.Pattern:
    return re.compile(rf"(?<![a-z0-9])(?:{words})(?![a-z0-9])", re.I)


_TECH_ROLE = _rx(r"engineer\w*|developer|scientist|programmer|sde|swe|quant\w*|software|front\s?-?end|back\s?-?end|full\s?-?stack")
_BUSINESS = _rx(
    r"marketing|sales|business|hr|human resources?|recruit\w*|talent|content|copywrit\w*|social media|seo|finance|"
    r"financial|account\w*|audit\w*|legal|law|operations?|management|manager|founder'?s?|brand\w*|"
    r"public relations|pr|community|customer|campus|ambassador|fundrais\w*|sourcing|supply chain|procurement|"
    r"consult\w*|strategy|growth|partnerships?|e-?commerce|admin\w*|event\w*|teach\w*|tax|treasury|investment|"
    r"equity|bd|product manage\w*|program manage\w*|lead generation|telecall\w*|journalis\w*|media|editorial|writer")
_CORE = _rx(
    r"embedded|vlsi|asic|fpga|rtl|hardware|electrical|electronics?|mechanical|civil|firmware|manufactur\w*|robotics?|"
    r"iot|semiconductor|silicon|physical design|design verification|digital design|analog|circuit|pcb|cad|automotive|"
    r"power systems?|mechatronics|instrumentation|chemical|structural|quality engineer\w*|maintenance|production|"
    r"process engineer\w*|aerodynamic\w*|aerospace|aeronautic\w*|cfd|vehicles?|solidworks|drone\w*|soc design|signal integrity|validation")
_CYBER = _rx(r"cyber\s?-?security|cyber|infosec|information security|security (?:engineer|research\w*|analyst|intern)|"
             r"application security|network security|penetration|pentest\w*|vapt|soc analyst|ethical hack\w*|appsec")
_AI = _rx(r"ai|ml|ai/ml|machine learning|deep learning|nlp|llms?|gen\s?-?ai|generative|computer vision|"
          r"artificial intelligence|agentic|prompt engineer\w*|perception")
_DESIGN = _rx(r"ui|ux|ui/ux|product design\w*|graphics?|visual|design\w*|figma|motion|animat\w*|video edit\w*|illustrat\w*")
_DATA = _rx(r"data|analytics|business intelligence|power bi|statistic\w*|quant\w*|data scien\w*")
_WEB = _rx(r"front\s?-?end|back\s?-?end|full\s?-?stack|web|react\w*|mern|mean|node(?:\.?js)?|next\.?js|wordpress|django|"
           r"angular|php|laravel|javascript|shopify")
_RESEARCH = _rx(r"research\w*|fellow\w*|govt|government|ministry|isro|drdo|scientist|policy|laborator\w*|scholars?|"
                r"summer (?:student|internship) program\w*")
_SOFTWARE = _rx(r"software|developer|sde|swe|programm\w*|java|python|c\+\+|golang|android|ios|flutter|mobile|app|devops|"
                r"cloud|aws|azure|sre|site reliability|qa|test\w*|automation|it|information technology|computer science|"
                r"systems? engineer\w*|platform|blockchain|game|unity|technology|technical|engineering|engineer|network\w*|"
                r"kernel|compiler|database|apis?|sap|salesforce")


def classify_domain(title: str, extra: str = "", hint: str | None = None) -> str | None:
    """Picks one of DOMAINS from the title first, then from skills / section text. None if nothing matches."""
    for text in (title, extra):
        t = clean_text(re.sub(r"\([^)]*\)", " ", text))      # "Graphic Design Intern (Social Media)" is a design role
        if not t:
            continue
        if _BUSINESS.search(t) and not _TECH_ROLE.search(t) and not re.search(r"\b(data|business) (analy|intelligence)", t, re.I):
            return "Marketing/Business/HR"
        if re.search(r"data cent(?:er|re)", t, re.I):
            return "Core/Electronics"
        for rx, dom in ((_CYBER, "Cyber Security"), (_CORE, "Core/Electronics"), (_AI, "AI/ML"), (_DATA, "Data Science"),
                        (_DESIGN, "UI/UX Design"), (_WEB, "Web Dev"), (_RESEARCH, "Research/Govt"),
                        (_SOFTWARE, "Software Dev"), (_BUSINESS, "Marketing/Business/HR")):
            if rx.search(t):
                return dom
    return hint


_SKILLS = ["Python", "Java", "JavaScript", "TypeScript", "C++", "SQL", "React", "Node.js", "Angular", "Django", "Flutter",
           "Android", "iOS", "AWS", "Azure", "Kubernetes", "Docker", "Linux", "Machine Learning", "Deep Learning", "NLP",
           "LLM", "Computer Vision", "Data Analytics", "Power BI", "Excel", "Figma", "Verilog", "VLSI", "FPGA", "RTL",
           "Embedded", "SEO", "Digital Marketing", "Social Media", "Spring Boot", "DevOps", "Statistics", "MATLAB"]


def extract_skills(text: str) -> list[str]:
    """Skills that are literally written in the listing's own text."""
    t = clean_text(text)
    return [s for s in _SKILLS if re.search(rf"(?<![\w+]){re.escape(s)}s?(?![\w+])", t, re.I)][:8]


def _inr(n: float) -> str:
    """Indian digit grouping: 150000 -> ₹1,50,000"""
    s = str(int(round(n)))
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        s = ",".join([*re.findall(r"\d{1,2}(?=(?:\d{2})*$)", head), tail])
    return f"₹{s}"


def _num(v: Any) -> float | None:
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def make_stipend(lo: Any, hi: Any, period: str = "month") -> tuple[str, int | None]:
    """Returns (display text, comparable ₹ per month). Amounts below ₹500 a month are data errors on the source."""
    lo_n, hi_n = _num(lo) or 0, _num(hi) or 0
    top = max(lo_n, hi_n)
    if top <= 0:
        return "Not disclosed", None
    lo_n = lo_n or top
    p = (period or "").lower()
    factor, unit = 1.0, "/month"
    if p.startswith(("year", "annual", "yr")):
        factor = 1 / 12
    elif p.startswith("week"):
        factor = 4
    elif p and not p.startswith("month"):
        factor, unit = 0.0, " (lump sum)"
    if factor == 0.0:
        text = _inr(top) if lo_n == top else f"{_inr(lo_n)} - {_inr(top)}"
        return text + unit, None
    if top * factor < 500:
        return "Not disclosed", None
    a, b = lo_n * factor, top * factor
    return (_inr(b) if round(a) == round(b) else f"{_inr(a)} - {_inr(b)}") + unit, int(round(b))


_AMOUNT = re.compile(r"(\d[\d,]*(?:\.\d+)?)\s*(k|l|lakhs?|lpa)?(?![\w])", re.I)


def parse_stipend_text(text: str) -> tuple[str, int | None]:
    """'₹8,000-12,000/month', '₹1L - ₹1.5L / yr', 'Unpaid' -> (display, ₹ per month)"""
    t = clean_text(text)
    if re.search(r"\bunpaid\b", t, re.I):
        return "Unpaid", 0
    nums = []
    for m in _AMOUNT.finditer(t.split("+")[0]):
        n, u = _num(m.group(1).replace(",", "")), (m.group(2) or "").lower()
        if n is not None:
            nums.append(n * (1000 if u == "k" else 100000 if u.startswith("l") else 1))
    if not nums:
        return "Not disclosed", None
    period = ("year" if re.search(r"yr|year|annum|lpa", t, re.I) else "week" if re.search(r"week", t, re.I)
              else "lump" if re.search(r"lump", t, re.I) else "month")
    return make_stipend(min(nums[:2]), max(nums[:2]), period)


def parse_work_mode(text: str) -> str:
    t = text or ""
    if re.search(r"hybrid", t, re.I):
        return "Hybrid"
    if re.search(r"remote|work from home|wfh|online|anywhere", t, re.I):
        return "Remote"
    return "Onsite"


def parse_duration(text: str) -> str:
    m = re.search(r"(\d{1,2})(?:\s*(?:-|to|–)\s*(\d{1,2}))?\s*\+?\s*-?\s*(month|week)s?\b", text or "", re.I)
    if not m:
        return "Not specified"
    n = f"{m.group(1)}-{m.group(2)}" if m.group(2) else m.group(1)
    unit = m.group(3).capitalize()
    return f"{n} {unit}{'' if n == '1' else 's'}"


def end_of_day(d: datetime) -> datetime:
    return d.astimezone(IST).replace(hour=23, minute=59, second=59, microsecond=0)


def parse_day_month(text: str, now: datetime | None = None) -> datetime | None:
    """'22 Feb' -> end of that day (IST). The list has no year: a date just gone stays in the past, else next one."""
    m = re.search(r"\b(\d{1,2})\s+([A-Za-z]{3,9})(?:\s+(\d{4}))?\b", text or "")
    mon = MONTHS.get(m.group(2)[:3].lower()) if m else None
    if not mon:
        return None
    now = (now or now_utc()).astimezone(IST)
    try:
        d = datetime(int(m.group(3) or now.year), mon, int(m.group(1)), 23, 59, 59, tzinfo=IST)
        if m.group(3):
            return d
        if d < now - timedelta(days=60):
            d = d.replace(year=d.year + 1)
        elif d > now + timedelta(days=305):
            d = d.replace(year=d.year - 1)
        return d
    except ValueError:
        return None


def parse_age(text: str, now: datetime | None = None) -> datetime | None:
    """'today', '3d', '2mo', '1 day ago', 'a few hours ago', '3 weeks ago' -> date"""
    t = clean_text(text).lower()
    now = now or now_utc()
    if re.search(r"today|just now|hour|minute", t):
        return now
    if "yesterday" in t:
        return now - timedelta(days=1)
    m = re.search(r"(\d+)\s*(d|w|mo|day|week|month)", t)
    if not m:
        return None
    unit = m.group(2)
    return now - timedelta(days=int(m.group(1)) * (30 if unit.startswith("mo") else 7 if unit.startswith("w") else 1))


def compute_status(apply_by: Any, opens: Any = None, now: datetime | None = None) -> str:
    """closed / upcoming / closing_soon (apply_by within 7 days) / ongoing. Decided only from real dates."""
    now = now or now_utc()
    end, start = to_date(apply_by), to_date(opens)
    if end and end < now:
        return "closed"
    if start and start > now:
        return "upcoming"
    if end and end - now < timedelta(days=CLOSING_SOON_DAYS):
        return "closing_soon"
    return "ongoing"


# --------------------------------------------------------------------------- #
# Normalising
# --------------------------------------------------------------------------- #

_TRACKING = re.compile(r"^(utm_\w+|ref|referrer)$", re.I)


def clean_link(u: Any) -> str | None:
    """Original apply link without utm/ref tracking parameters."""
    if not isinstance(u, str) or not u.strip().lower().startswith(("http://", "https://")):
        return None
    p = urlparse(u.strip().replace("&amp;", "&"))
    if not p.netloc:
        return None
    q = [(k, v) for k, v in parse_qsl(p.query, keep_blank_values=True) if not _TRACKING.match(k)]
    return urlunparse(p._replace(query=urlencode(q)))


def item(source: str, *, title: Any, company: Any, link: Any, location: Any = "", mode: str | None = None,
         stipend: tuple[str, int | None] = ("Not disclosed", None), duration: str | None = None, apply_by: Any = None,
         opens: Any = None, posted: Any = None, skills: list | None = None, eligibility: str = "", logo: Any = None,
         key: Any = None, hint: str | None = None) -> dict | None:
    """Builds one record of the Internship model. None when a compulsory field is missing."""
    title, company, link = clean_text(title), clean_text(company), clean_link(link)
    if not (title and company and link):
        return None
    skills = list(dict.fromkeys(s for s in (clean_text(x) for x in skills or []) if s))[:10]
    domain = classify_domain(title, " ".join(skills), hint)
    if not domain:
        return None
    location = clean_text(location)
    raw_id = str(key) if key else hashlib.sha1(link.lower().encode()).hexdigest()[:14]
    slug = re.sub(r"[^a-z0-9]+", "-", source.lower()).strip("-")
    return {
        "externalId": f"{slug}-{raw_id}",
        "title": title[:200],
        "company": company[:120],
        "domain": domain,
        "location": location[:160] or "Not specified",
        "work_mode": mode or parse_work_mode(f"{location} {title}"),
        "stipend": stipend[0],
        "stipend_monthly": stipend[1],     # ₹ per month, used by the stipend filter. None = not disclosed
        "duration": duration or parse_duration(title),
        "apply_by": to_date(apply_by),     # None = the company gives no closing date
        "skills": skills or extract_skills(f"{title} {eligibility}"),
        "eligibility": clean_text(eligibility)[:400] or "See official website",
        "apply_link": link,
        "source": source,
        "opens_on": to_date(opens),
        "posted_date": to_date(posted),
        "logo": logo if isinstance(logo, str) and logo.startswith("https://") else None,
    }


# --------------------------------------------------------------------------- #
# 1. UNSTOP
# --------------------------------------------------------------------------- #

def map_unstop(o: dict) -> dict | None:
    regn, job = o.get("regnRequirements") or {}, o.get("jobDetail") or {}
    kind = str(job.get("type") or "").lower()
    mode = ("Hybrid" if "hybrid" in kind else "Remote" if kind in ("wfh", "remote", "online", "work_from_home")
            else "Onsite" if kind else parse_work_mode(str(o.get("region") or "")))
    places = []
    for loc in (job.get("locations") or o.get("locations") or []):
        name = pick(loc, ["city", "name", "location"]) if isinstance(loc, dict) else loc
        if isinstance(name, str) and name not in places:
            places.append(name)
    addr = o.get("address_with_country_logo") or {}
    if not places and addr.get("city"):
        places = [", ".join(x for x in (addr.get("city"), addr.get("state")) if isinstance(x, str) and x)]
    location = ", ".join(places[:5]) or ("Work from home" if mode == "Remote" else "")

    if str(job.get("paid_unpaid") or "").lower() == "unpaid":
        stipend: tuple[str, int | None] = ("Unpaid", 0)
    elif job.get("not_disclosed") or job.get("show_salary") in (0, False) or job.get("currency") not in (None, "", "fa-rupee"):
        stipend = ("Not disclosed", None)
    else:
        stipend = make_stipend(job.get("min_salary"), job.get("max_salary"), str(job.get("pay_in") or "monthly"))

    skills = [s.get("skill_name") or s.get("skill") for s in o.get("required_skills") or [] if isinstance(s, dict)]
    eligible = [f.get("name") for f in o.get("filters") or [] if isinstance(f, dict) and f.get("type") == "eligible"]
    details = clean_text(o.get("details") or "")
    span = r"(\d{1,2}(?:\s*(?:-|to|–)\s*\d{1,2})?\s*-?\s*(?:month|week)s?)"
    m = (re.search(rf"(?:duration|internship period|tenure)\W{{0,12}}{span}", details, re.I)
         or re.search(rf"{span}\W+(?:[\w-]+\W+){{0,3}}internship", details, re.I))
    return item(
        UNSTOP, title=o.get("title"), company=(o.get("organisation") or {}).get("name"),
        link=o.get("seo_url") or abs_url(o.get("public_url"), "https://unstop.com/"), location=location, mode=mode,
        stipend=stipend, duration=parse_duration(m.group(1)) if m else None,
        apply_by=regn.get("end_regn_dt") or o.get("end_date"), opens=regn.get("start_regn_dt"),
        posted=regn.get("start_regn_dt") or o.get("approved_date"), skills=skills,
        eligibility=", ".join(x for x in eligible if x), logo=o.get("logoUrl2"), key=o.get("id"),
        hint="Marketing/Business/HR")


def fetch_unstop(s: requests.Session) -> list[dict | None]:
    out: list[dict | None] = []
    for page in range(1, UNSTOP_PAGES + 1):
        try:
            r = s.get("https://unstop.com/api/public/opportunity/search-result",
                      params={"opportunity": "internships", "page": page, "per_page": 30, "oppstatus": "open"},
                      headers={"Accept": "application/json", "Referer": "https://unstop.com/internships"}, timeout=TIMEOUT)
            r.raise_for_status()
            data = (r.json() or {}).get("data") or {}
        except (requests.RequestException, ValueError):
            if out:          # keep the pages that already arrived
                break
            raise
        rows = data.get("data") or []
        out += [map_unstop(o) for o in rows if isinstance(o, dict)]
        if not rows or not data.get("next_page_url"):
            break
    return out


# --------------------------------------------------------------------------- #
# 2. CUTSHORT
# --------------------------------------------------------------------------- #

CUTSHORT_URL = "https://cutshort.io/jobs/internship-jobs"
CUTSHORT_MAX_AGE = timedelta(days=int(os.getenv("INTERNSHIP_CUTSHORT_MAX_AGE_DAYS", "365")))   # old posts stay on the site


def _looks_like_cutshort_job(o: dict) -> bool:
    return bool(o.get("headline") and o.get("publicUrl") and isinstance(o.get("companyDetails"), dict))


def _object_id_date(value: Any) -> datetime | None:
    """Cutshort ids are MongoDB ObjectIds: the first 8 hex digits are the creation time."""
    if not re.fullmatch(r"[0-9a-f]{24}", str(value or "")):
        return None
    return datetime.fromtimestamp(int(str(value)[:8], 16), tz=timezone.utc)


def map_cutshort(o: dict) -> dict | None:
    if "internship" not in (o.get("roleTypes") or []) and not re.search(r"\bintern", str(o["headline"]), re.I):
        return None
    posted = _object_id_date(o.get("_id"))
    if posted and posted < now_utc() - CUTSHORT_MAX_AGE:
        return None
    pay, about = o.get("salaryRange") or {}, clean_text(o.get("sanitizedComment"))
    # Cutshort stores yearly amounts, also when it shows them per month.
    stipend = (("Not disclosed", None) if pay.get("hideSalary") or pay.get("currency") != "INR"
               else make_stipend(pay.get("minVanity") or pay.get("userMin"), pay.get("maxVanity") or pay.get("userMax"), "year"))
    if re.search(r"\bunpaid\b", about, re.I):
        stipend = ("Unpaid", 0)
    remote = str(o.get("remoteType") or "")
    places = [p for p in o.get("locations") or [] if isinstance(p, str)]
    firm = o["companyDetails"]
    last = re.search(r"apply by\W{0,4}(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]{3,9}),?\s+(\d{4})", about, re.I)
    m = re.search(r"duration\W{0,12}(\d{1,2}(?:\s*(?:-|to|–)\s*\d{1,2})?\s*-?\s*(?:month|week)s?)", about, re.I)
    return item(CUTSHORT, title=o["headline"], company=firm.get("name"), link=o["publicUrl"],
                location=", ".join(places[:5]) or ("Work from home" if remote == "remote_only" else ""),
                mode="Remote" if remote == "remote_only" else "Hybrid" if remote == "remote_okay" else "Onsite",
                stipend=stipend, duration=parse_duration(m.group(1)) if m else None,
                apply_by=parse_day_month(" ".join(last.groups())) if last else None, posted=posted,
                skills=[s for s in o.get("allSkills") or [] if isinstance(s, str) and s.lower() != "internship"],
                logo=firm.get("logo"), key=o.get("_id"), hint="Marketing/Business/HR")


def parse_cutshort(soup: BeautifulSoup) -> list[dict | None]:
    """The page carries its own job list as JSON (script#__NEXT_DATA__)."""
    return [map_cutshort(o) for o in deep_collect(embedded_json(soup), _looks_like_cutshort_job, [])]


def fetch_cutshort(s: requests.Session) -> list[dict | None]:
    return parse_cutshort(get_soup(s, CUTSHORT_URL))


# --------------------------------------------------------------------------- #
# 3. GITHUB LISTS (raw markdown)
# --------------------------------------------------------------------------- #

RAW = "https://raw.githubusercontent.com"
_MD_LINK = re.compile(r"\[([^\]]*)\]\((https?://[^)\s]+)\)")
_FLAGS = re.compile(r"[\U0001F1E6-\U0001F1FF\U0001F100-\U0001F1E5\U0001F200-\U0001FAFF\u2600-\u27BF\u2B50\uFE0F✓↳]")


def _raw(s: requests.Session, path: str) -> str:
    r = s.get(f"{RAW}/{path}", timeout=40, headers={"Accept": "text/plain"})
    r.raise_for_status()
    r.encoding = "utf-8"
    return r.text


def md_text(cell: str) -> str:
    """Markdown table cell -> plain text (keeps link text, drops emoji, escapes and bold)."""
    t = re.sub(r"<br\s*/?>", ": ", cell)
    t = _MD_LINK.sub(r"\1", t)
    t = re.sub(r"\\([^\w\s])", r"\1", t).replace("**", "").replace("~~", "")
    return clean_text(_FLAGS.sub("", t))


def md_cells(line: str) -> list[str]:
    return [c.strip() for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]


def md_apply(cell: str) -> str | None:
    links = _MD_LINK.findall(cell)
    return next((u for t, u in links if "apply" in t.lower()), links[0][1] if links else None)


_SECTION_HINT = (("software", "Software Dev"), ("quant", "Data Science"), ("core", "Core/Electronics"),
                 ("research", "Research/Govt"), ("govt", "Research/Govt"), ("government", "Research/Govt"))


def parse_india_tech(md: str) -> list[dict | None]:
    """| Company | Role | Who can apply | Where | Closes | Apply | Telegram |"""
    out, section = [], ""
    for line in md.splitlines():
        if line.startswith("## "):
            section = line.lower()
            continue
        if not line.startswith("|") or "[Apply]" not in line or re.search(r"hackathon|competition|scholarship|closed", section):
            continue
        c = md_cells(line)
        if len(c) < 6 or "full-time job" in c[1].lower():
            continue
        hint = next((d for k, d in _SECTION_HINT if k in section), None)
        role = md_text(c[1])
        found = item(GH_INDIA, title=role, company=md_text(c[0]), link=md_apply(c[5]), location=md_text(c[3]),
                     apply_by=parse_day_month(c[4]), eligibility=md_text(c[2]), hint=hint)
        if found and "research" in section:
            found["domain"] = "Research/Govt"
        out.append(found)
    return out


class NoMatch(Exception):
    """The source answered, but has no row for students in India right now. Not a failure."""


def _for_india(location: str) -> bool:
    loc = location.lower()
    return bool(re.search(r"\bindia\b", loc)) or loc.strip() == "remote"


def parse_summer(md: str) -> list[dict | None]:
    """HTML tables inside the README: Company, Role, Location, Application, Age. Only India / open remote rows."""
    out, company, total = [], "", 0
    for row in re.findall(r"<tr>(.*?)</tr>", md, re.S):
        cells = re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)
        if len(cells) < 5:
            continue
        total += 1
        name = clean_text(_FLAGS.sub("", cells[0]))
        company = name or company          # "↳" means: same company as the row above
        location = clean_text(re.sub(r"<[^>]+>", ", ", cells[2])).strip(", ")
        if "🔒" in row or not _for_india(location):
            continue
        a = BeautifulSoup(cells[3], "lxml").find("a", href=True)
        out.append(item(GH_SUMMER, title=_FLAGS.sub("", cells[1]), company=company, link=a["href"] if a else None,
                        location=re.sub(r"(,\s*)+", ", ", location), posted=parse_age(cells[4]), hint="Software Dev"))
    if total and not any(out):
        raise NoMatch(f"{total} rows checked, none for India right now")
    return out


def parse_gullyhire(md: str) -> list[dict | None]:
    """| Company | Role | Location | Sector | Apply · Details | Posted |  (newest first, global companies first)"""
    rows = []
    for line in md.split("\n## Fresher jobs", 1)[0].splitlines():
        if not line.startswith("| **") or "[Apply]" not in line:
            continue
        c = md_cells(line)
        if len(c) < 6 or not _rx(r"intern\w*|trainee|apprentice\w*|co-?op|fellow\w*|student").search(c[1]):
            continue
        posted = parse_age(c[5])
        if not posted or posted < now_utc() - timedelta(days=15):
            continue
        link = md_apply(c[4]) or ""
        rows.append(("internshala.com" in link, "🌍" not in c[0], -posted.timestamp(), c, link, posted))
    rows.sort(key=lambda r: r[:3])
    out: list[dict | None] = []
    per_company: dict[str, int] = {}
    for *_, c, link, posted in rows:
        company, title = md_text(c[0]), md_text(c[1])
        if per_company.get(company, 0) >= 5:      # one company must not fill the whole list
            continue
        location = md_text(c[2]).replace("*", "").strip(" ·")
        found = item(GH_GULLY, title=title, company=company, link=link, location=location.replace(" · ", ", "), posted=posted)
        if found:
            per_company[company] = per_company.get(company, 0) + 1
            out.append(found)
        if len(out) >= GULLYHIRE_MAX:
            break
    return out


def fetch_india_tech(s: requests.Session) -> list[dict | None]:
    return parse_india_tech(_raw(s, "iitian-vibes/India-Tech-Internships/main/README.md"))


def fetch_summer(s: requests.Session) -> list[dict | None]:
    return parse_summer(_raw(s, "SimplifyJobs/Summer2026-Internships/dev/README.md"))


def fetch_gullyhire(s: requests.Session) -> list[dict | None]:
    return parse_gullyhire(_raw(s, "Paulie-Aditya/india-internships-and-fresher-jobs/main/README.md"))


# --------------------------------------------------------------------------- #
# 4. INTERNSHALA (backup)
# --------------------------------------------------------------------------- #

def parse_internshala(soup: BeautifulSoup) -> list[dict | None]:
    out = []
    for card in soup.select(".individual_internship"):
        a = card.select_one("a.job-title-href, .job-internship-name a, h3 a, h2 a")
        href = card.get("data-href") or (a.get("href") if a else None)
        if not a or not href:
            continue

        def txt(sel: str) -> str:
            el = card.select_one(sel)
            return clean_text(el.get_text(" ")) if el else ""

        location = txt(".locations, .location_link")
        posted = txt(".status-success, .status-info, .status-inactive, .status")
        out.append(item(INTERNSHALA, title=a.get_text(" "), company=txt(".company-name") or txt(".company_name"),
                        link=abs_url(href, "https://internshala.com"), location=location,
                        stipend=parse_stipend_text(txt(".stipend")), duration=parse_duration(card.get_text(" ")),
                        posted=parse_age(posted), skills=[x.get_text(" ") for x in card.select(".job_skill, .round_tabs")],
                        key=card.get("internshipid"), hint="Marketing/Business/HR"))
    return out


def fetch_internshala(s: requests.Session) -> list[dict | None]:
    return parse_internshala(get_soup(s, "https://internshala.com/internships/"))


# --------------------------------------------------------------------------- #
# Everything together
# --------------------------------------------------------------------------- #

SOURCES: dict[str, Callable[[requests.Session], list[dict | None]]] = {
    GH_INDIA: fetch_india_tech, GH_SUMMER: fetch_summer, UNSTOP: fetch_unstop, CUTSHORT: fetch_cutshort,
    GH_GULLY: fetch_gullyhire, INTERNSHALA: fetch_internshala,
}


def _run_source(name: str) -> list[dict]:
    with _session() as s:
        return [x for x in SOURCES[name](s) if x]


def dedupe_key(i: dict) -> str:
    return re.sub(r"[^a-z0-9|+]+", "", f"{i['company']}|{i['title']}|{i['location'][:12]}".lower())


def fetch_all_internships() -> dict:
    """
    Fetches all main sources in parallel, then Internshala if it is needed.
    Returns {"internships": [...], "report": {source: {ok, count, fetched, error}}, "fetchedAt": dt}
    """
    now = now_utc()
    report: dict[str, dict] = {}
    items: list[dict] = []
    seen: set[str] = set()

    def collect(name: str, rows: list[dict] | Exception) -> None:
        if isinstance(rows, Exception) or not rows:
            error = str(rows)[:300] if isinstance(rows, Exception) else "No data returned"
            report[name] = {"ok": False, "count": 0, "fetched": 0, "error": error}
            log.warning("[internships] %s FAILED: %s", name, error)
            return
        kept = 0
        for i in rows:
            keys = {i["apply_link"].rstrip("/").lower(), dedupe_key(i)}
            if keys & seen or compute_status(i["apply_by"], i["opens_on"], now) == "closed":
                continue
            seen.update(keys)
            i["status"] = compute_status(i["apply_by"], i["opens_on"], now)
            items.append(i)
            kept += 1
        report[name] = {"ok": True, "count": kept, "fetched": len(rows)}
        log.info("[internships] %s: %d live (of %d fetched)", name, kept, len(rows))

    with ThreadPoolExecutor(max_workers=len(MAIN_SOURCES)) as pool:
        futures = {name: pool.submit(_run_source, name) for name in MAIN_SOURCES}
        for name, fut in futures.items():
            try:
                collect(name, fut.result())
            except NoMatch as e:
                report[name] = {"ok": True, "count": 0, "fetched": 0, "note": str(e)}
                log.info("[internships] %s: %s", name, e)
            except Exception as e:  # noqa: BLE001 - one bad source must not stop the rest
                collect(name, e)

    if len(items) < MIN_INTERNSHIPS or not (report[UNSTOP]["ok"] and report[CUTSHORT]["ok"]):
        try:
            collect(BACKUP_SOURCE, _run_source(BACKUP_SOURCE))
        except Exception as e:  # noqa: BLE001
            collect(BACKUP_SOURCE, e)
    return {"internships": items, "report": report, "fetchedAt": now}


def summary(items: list[dict]) -> str:
    """'Fetched 312 internships - Microsoft, PayPal, Rubrik...' built only from what was really fetched."""
    names = list(dict.fromkeys(i["company"] for i in items))
    if not names:
        return "Fetched 0 internships"
    return f"Fetched {len(items)} internships - {', '.join(names[:8])}{'...' if len(names) > 8 else ''}"


# --------------------------------------------------------------------------- #
# CLI:  python -m services.internship_fetcher
# --------------------------------------------------------------------------- #

if __name__ == "__main__":
    import sys

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")      # ₹ prints on Windows terminals too
    logging.basicConfig(level=logging.ERROR, format="%(message)s")
    result = fetch_all_internships()
    print("\nSOURCE REPORT")
    for src, r in result["report"].items():
        print(f"  {'OK  ' if r['ok'] else 'FAIL'} {src:<25} live={r['count']:<4} fetched={r['fetched']:<4} {(r.get('error') or r.get('note') or '')[:120]}")
    print("\nDOMAINS")
    for dom in DOMAINS:
        print(f"  {dom:<23} {sum(i['domain'] == dom for i in result['internships'])}")
    print("\nFIRST 25 LIVE INTERNSHIPS")
    for i in result["internships"][:25]:
        by = i["apply_by"].astimezone(IST).strftime("%d %b %Y") if i["apply_by"] else "no closing date"
        print(f"  [{i['source']}] {i['company']}: {i['title'][:70]}")
        print(f"      {i['domain']} | {i['work_mode']} | {i['location'][:40]} | {i['stipend']} | {by} | {i['status']}")
        print(f"      {i['apply_link']}")
    print("\n" + summary(result["internships"]))
