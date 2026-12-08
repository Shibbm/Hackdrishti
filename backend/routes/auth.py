from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from security import check_key, rate_limit

router = APIRouter(prefix="/api/auth", tags=["auth"])


class LoginIn(BaseModel):
    role: Literal["admin", "hod"]
    key: str


@router.post("/login", dependencies=[Depends(rate_limit("login", 20, 900))])
def login(body: LoginIn):
    if not check_key(body.role, body.key):
        raise HTTPException(401, "Wrong access key")
    return {"ok": True, "role": body.role}
