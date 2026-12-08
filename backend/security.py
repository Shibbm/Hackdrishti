"""Access-key auth for Admin / HOD and a tiny in-memory rate limiter."""
import hmac
import threading
import time
from collections import defaultdict, deque

from fastapi import Header, HTTPException, Request

from config import settings


def check_key(role: str, key: str | None) -> bool:
    expected = {"admin": settings.admin_key, "hod": settings.hod_key}.get(role)
    return bool(expected) and hmac.compare_digest(str(key or ""), expected)


def require_admin(x_access_key: str | None = Header(default=None)):
    if not check_key("admin", x_access_key):
        raise HTTPException(401, "Invalid ADMIN access key")


def require_hod(x_access_key: str | None = Header(default=None)):
    if not check_key("hod", x_access_key):
        raise HTTPException(401, "Invalid HOD access key")


_hits: dict[str, deque] = defaultdict(deque)
_hits_lock = threading.Lock()


def rate_limit(name: str, limit: int, window_sec: int):
    def dep(request: Request):
        ip = request.client.host if request.client else "?"
        key, now = f"{name}:{ip}", time.monotonic()
        with _hits_lock:
            q = _hits[key]
            while q and now - q[0] > window_sec:
                q.popleft()
            if len(q) >= limit:
                raise HTTPException(429, "Thoda ruk ke try karo, bahut baar try kar liya")
            q.append(now)
    return dep
