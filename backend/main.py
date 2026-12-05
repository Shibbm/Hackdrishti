"""
HackDrishti API - FastAPI
Run:  python main.py
Docs: http://localhost:8000/docs
"""
import logging
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from config import check_settings, settings
from database import ensure_indexes, get_db, utcnow
from routes import admin, auth, hackathons, hod, registrations
from services.hackathon_store import is_stale, refresh_in_background
from services.scheduler import start_scheduler, stop_scheduler

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


@asynccontextmanager
async def lifespan(app: FastAPI):
    check_settings()
    get_db()
    ensure_indexes()
    start_scheduler()
    if is_stale():
        refresh_in_background("startup")
    yield
    stop_scheduler()


app = FastAPI(title="HackDrishti API", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.frontend_url.split(",") if o.strip()],
    allow_methods=["*"],
    allow_headers=["*"],
)


# The React app reads errors from {"error": "..."}
@app.exception_handler(HTTPException)
async def http_error(_: Request, exc: HTTPException):
    return JSONResponse({"error": exc.detail}, status_code=exc.status_code)


@app.exception_handler(RequestValidationError)
async def validation_error(_: Request, exc: RequestValidationError):
    msgs = []
    for e in exc.errors():
        field = ".".join(str(x) for x in e.get("loc", []) if x != "body")
        msg = str(e.get("msg", "")).replace("Value error, ", "")
        msgs.append(f"{field}: {msg}" if field else msg)
    return JSONResponse({"error": "; ".join(msgs)}, status_code=400)


@app.exception_handler(Exception)
async def server_error(_: Request, exc: Exception):
    logging.exception("Unhandled error")
    return JSONResponse({"error": str(exc) or "Server error"}, status_code=500)


@app.get("/api/health")
def health():
    return {"ok": True, "time": utcnow().isoformat()}


for r in (auth.router, hackathons.router, registrations.router, admin.router, hod.router):
    app.include_router(r)


if __name__ == "__main__":
    uvicorn.run("main:app", host=settings.host, port=settings.port, reload=False)
