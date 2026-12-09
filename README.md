# HackDrishti: Live Hackathon Portal

Live hackathons from **Devpost, DoraHacks, Unstop, HackerEarth, MLH and Devfolio**, with an Admin → HOD approval flow, scheduled HTML mails and student registration tracking.

**Real live data only.** There is no seed file, no dummy JSON and no hardcoded hackathon anywhere. If every source fails or nothing is live, the UI shows **"No Live Hackathons Found"**.

## Tech stack
| Part | Tech |
|---|---|
| Frontend | React + Vite + TypeScript + Tailwind CSS |
| Backend | Python + FastAPI (uvicorn) |
| Database | MongoDB (pymongo) |
| Scraper | requests + BeautifulSoup (lxml) |
| Email | Resend API (`resend`) |
| Scheduler | APScheduler |

## Folder structure
```
HackDrishti/
  frontend/                    React app
  backend/
    main.py                    FastAPI app (python main.py)
    config.py                  settings from .env
    database.py                MongoDB connection + JSON helpers
    security.py                Admin/HOD access keys, rate limiting
    routes/                    hackathons, admin, hod, registrations, auth
    services/
      hackathon_fetcher.py     live scraper for the 6 sources
      hackathon_store.py       syncs scraped data into MongoDB
      email_service.py         Resend HTML mail + Top 5 digest
      scheduler.py             APScheduler jobs
    requirements.txt
    .env.example
```

## Run it
**1. MongoDB:** install MongoDB Community locally, or create a free MongoDB Atlas cluster and copy its connection string.

**2. Backend** (Python 3.10+)
```bash
cd backend
python -m venv venv
venv\Scripts\activate            # Windows   (macOS/Linux: source venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env           # macOS/Linux: cp .env.example .env, then fill in the values

python -m services.hackathon_fetcher   # test live data: prints what each source returns right now
python main.py                         # API on http://localhost:8000  (docs: /docs)
```

**3. Frontend** (new terminal)
```bash
cd frontend
npm install
npm run dev                       # http://localhost:5173  (/api is proxied to :8000)
```

### Email (Resend)
All mail goes through the Resend API; Gmail SMTP is not used. Set `RESEND_API_KEY` (Resend → API Keys).
Until a domain is verified in Resend → Domains, leave `RESEND_FROM` empty and set `RESEND_OWNER_EMAIL` to your Resend account email:
mail then goes from `onboarding@resend.dev` to that address only. After verifying a domain, set `RESEND_FROM=HackDrishti <mail@yourdomain>`.

## How live data works (`backend/services/hackathon_fetcher.py`)
| Source | Primary method | Fallback |
|---|---|---|
| Devpost | Public JSON API behind devpost.com/hackathons | BeautifulSoup scrape of the listing |
| DoraHacks | Public JSON API | Embedded page JSON (`__NEXT_DATA__`) |
| Unstop | Public search API behind unstop.com/hackathons | none |
| HackerEarth | Public events JSON feed | BeautifulSoup scrape of /challenges/hackathon |
| MLH | BeautifulSoup scrape of the current season page (JSON-LD, microdata, cards) | previous season page |
| Devfolio | Public search API | Embedded page JSON |

- All 6 sources are fetched in parallel. If one fails, the others still show, and that source's last real data stays in MongoDB until its next successful scrape.
- Every item needs a title and a real `sourceUrl`. Ended hackathons are dropped.
- **Status is computed on the backend from real dates:** `upcoming` (start in the future), `ongoing` (started, deadline not passed), `endingSoon` (deadline within `ENDING_SOON_DAYS`, default 3).
- Auto-refresh every 6 hours (APScheduler), plus on startup, plus on demand when data is older than 6 hours.

## API
| Method | Path | Who |
|---|---|---|
| GET | `/api/hackathons/live?status=ongoing\|upcoming\|endingSoon&source=&mode=&q=` | public |
| GET | `/api/hackathons/{id}` | public |
| POST | `/api/hackathons/refresh` | public, rate limited |
| POST | `/api/registrations` | student (all 5 fields compulsory) |
| POST | `/api/auth/login` `{role, key}` | admin / hod |
| GET/POST | `/api/admin/selections` (send Top 5 to HOD) | admin (`x-access-key` header) |
| GET | `/api/hod/selections` | hod |
| POST | `/api/hod/selections/{id}/approve` · `/reject` · `/test-mail` | hod |
| GET | `/api/hod/registrations` · `/api/hod/mail-logs` | hod |

Interactive docs: http://localhost:8000/docs

## Flow
1. **Student home** shows only live hackathons, with Ongoing / Upcoming / Ending Soon tabs. A card opens the detail page with the **official website link**.
2. **Admin** (`/admin`) selects up to 5 and clicks **Send to HOD**. The HOD also gets a notification mail.
3. **HOD** (`/hod`) sees full details, then **Approve & Schedule** (Monday & Thursday, 10:00 AM IST) or **Reject**.
4. **Mail:** on schedule, an HTML mail with the Top 5 and their official links goes to `STUDENT_EMAILS` via Resend. Hackathons that ended in the meantime are left out. **Send Test Mail Now** sends immediately.
5. **Registration:** Full Name, Roll No., Branch, Section, College Email (all required, `@abes.ac.in` enforced via `COLLEGE_EMAIL_DOMAIN`), saved in MongoDB.
6. **HOD tracking** table: Name | Roll No. | Branch | Section | Hackathon | Date, with search and CSV export.

## Notes
- Scrapers depend on each site's public pages and APIs. If a site changes its layout or blocks your IP, that source shows as "unavailable" in the UI and the others keep working. Check the log line `[fetcher] <Source>: ...`.
- Scheduled mails need the backend running at 10:00 AM on Monday and Thursday (keep it on an always-on host such as Render, Railway or a VPS).
