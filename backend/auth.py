"""Established Argon2 hashing and JWT library; current DB role is authoritative."""

from datetime import datetime, timedelta, timezone
import os
import time
from threading import Lock

import jwt
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pwdlib import PasswordHash
from psycopg.rows import dict_row

from backend.database import connect_database
from backend.schemas import Token, User

router = APIRouter(prefix="/auth", tags=["Authentication"])
bearer = OAuth2PasswordBearer(tokenUrl="auth/token")
password_hash = PasswordHash.recommended()
dummy_hash = password_hash.hash("dummy-not-a-login")
attempts = {}
lock = Lock()
MAX_LOGIN_PEERS = 4096


def secret():
    key = os.getenv("JWT_SECRET", "")
    if len(key) < 32 or key.startswith("replace_"):
        raise HTTPException(503, "JWT_SECRET must be configured")
    return key


def find_user(field, value):
    if field not in ("id", "username"):
        raise ValueError("Unsupported user lookup")
    with connect_database() as conn:
        return (
            conn.cursor(row_factory=dict_row)
            .execute(f"SELECT * FROM users WHERE {field}=%s", (value,))
            .fetchone()
        )


def current_user(token: str = Depends(bearer)):
    try:
        claims = jwt.decode(
            token,
            secret(),
            algorithms=["HS256"],
            issuer="policyguard",
            audience="policyguard-api",
            options={"require": ["exp", "iat", "sub", "iss", "aud"]},
        )
        ident = int(claims["sub"])
        if not 1 <= ident <= 9223372036854775807:
            raise ValueError("Invalid user identifier")
        user = find_user("id", ident)
    except (jwt.InvalidTokenError, ValueError, KeyError):
        raise HTTPException(
            401, "Invalid or expired token", headers={"WWW-Authenticate": "Bearer"}
        ) from None
    if not user or not user["active"]:
        raise HTTPException(
            401, "Inactive or unknown user", headers={"WWW-Authenticate": "Bearer"}
        )
    return User(**user)


def approver(user: User = Depends(current_user)):
    if user.role != "approver":
        raise HTTPException(403, "Approver role required")
    return user


@router.post("/token", response_model=Token)
def login(request: Request, form: OAuth2PasswordRequestForm = Depends()):
    peer = request.client.host if request.client else "unknown"
    now = time.monotonic()
    with lock:
        for key in list(attempts):
            attempts[key] = [t for t in attempts[key] if now - t < 60]
            if not attempts[key]:
                del attempts[key]
        if peer not in attempts and len(attempts) >= MAX_LOGIN_PEERS:
            raise HTTPException(429, "Login capacity reached; try again later", headers={"Retry-After": "60"})
        attempts.setdefault(peer, [])
        if len(attempts[peer]) >= 20:
            raise HTTPException(429, "Too many login attempts; wait one minute", headers={"Retry-After": "60"})
        attempts[peer].append(now)
    if not 1 <= len(form.username) <= 120 or not 1 <= len(form.password) <= 1024:
        raise HTTPException(422, "Invalid credential length")
    user = find_user("username", form.username)
    valid = password_hash.verify(
        form.password, user["password_hash"] if user else dummy_hash
    )
    if not user or not valid or not user["active"]:
        raise HTTPException(
            401, "Invalid credentials", headers={"WWW-Authenticate": "Bearer"}
        )
    return Token(
        access_token=jwt.encode(
            {
                "sub": str(user["id"]),
                "iss": "policyguard",
                "aud": "policyguard-api",
                "iat": datetime.now(timezone.utc),
                "exp": datetime.now(timezone.utc) + timedelta(minutes=60),
            },
            secret(),
            algorithm="HS256",
        )
    )


@router.get("/me", response_model=User)
def me(user: User = Depends(current_user)):
    return user


def seed_users():
    with connect_database() as conn:
        for name, role, key in [
            ("engineer", "engineer", "ENGINEER_PASSWORD"),
            ("approver", "approver", "APPROVER_PASSWORD"),
        ]:
            password = os.getenv(key, "")
            # Short role-name passwords are permitted only for this opt-in local demo.
            demo_password = (
                os.getenv("ALLOW_INSECURE_DEMO_PASSWORDS") == "1"
                and password == name
            )
            if (len(password) < 12 and not demo_password) or password.startswith(
                "replace_"
            ):
                raise ValueError(f"{key} must contain at least 12 characters")
            conn.execute(
                "INSERT INTO users(username,password_hash,role) VALUES (%s,%s,%s) ON CONFLICT(username) DO NOTHING",
                (name, password_hash.hash(password), role),
            )


if __name__ == "__main__":
    seed_users()
    print("Demo accounts ready; passwords are local environment values")
