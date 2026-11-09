"""Who is calling: password logins with short-lived JWTs for people, API keys for n8n."""

import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from typing import Annotated

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import Depends, Header, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel
from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from app.config import Settings
from app.domain import UserRole
from app.models import ApiKey, User

_hasher = PasswordHasher()
# Checked when the email is unknown, so both failures take the same time.
_DUMMY_HASH = _hasher.hash("not a real password")
_bearer = HTTPBearer(auto_error=False)


class AuthUser(BaseModel):
    id: int
    email: str
    role: UserRole
    tenant_id: int


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def _secret(settings: Settings) -> str:
    if not settings.jwt_secret:
        raise HTTPException(503, "JWT_SECRET is not set")
    return settings.jwt_secret


def create_token(user: AuthUser, settings: Settings) -> str:
    claims = {
        "sub": str(user.id),
        "email": user.email,
        "role": user.role,
        "tenant_id": user.tenant_id,
        "exp": datetime.now(UTC) + timedelta(hours=settings.token_hours),
    }
    return jwt.encode(claims, _secret(settings), algorithm="HS256")


def login(engine: Engine, settings: Settings, email: str, password: str) -> str:
    with Session(engine) as session:
        user = session.scalar(select(User).where(User.email == email.strip().lower()))
    try:
        _hasher.verify(user.password_hash if user else _DUMMY_HASH, password)
    except VerificationError:
        user = None
    # One message for both, so the response doesn't reveal which emails exist.
    if user is None:
        raise HTTPException(401, "Wrong email or password")
    return create_token(
        AuthUser(id=user.id, email=user.email, role=user.role, tenant_id=user.tenant_id), settings
    )


def _unauthorized(message: str) -> HTTPException:
    return HTTPException(401, message, headers={"WWW-Authenticate": "Bearer"})


def current_user(
    request: Request, credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)]
) -> AuthUser:
    if credentials is None:
        raise _unauthorized("Not logged in")
    try:
        claims = jwt.decode(
            credentials.credentials,
            _secret(request.app.state.settings),
            algorithms=["HS256"],
            options={"require": ["exp", "sub"]},
        )
    except jwt.InvalidTokenError:
        raise _unauthorized("Login expired or invalid; log in again") from None
    return AuthUser(id=int(claims["sub"]), **claims)


def require_reviewer(user: Annotated[AuthUser, Depends(current_user)]) -> AuthUser:
    # Admins can do everything reviewers can.
    if user.role not in {UserRole.REVIEWER, UserRole.ADMIN}:
        raise HTTPException(403, "Needs the reviewer role")
    return user


def require_admin(user: Annotated[AuthUser, Depends(current_user)]) -> AuthUser:
    if user.role != UserRole.ADMIN:
        raise HTTPException(403, "Needs the admin role")
    return user


def _key_hash(key: str) -> str:
    # The key is 256 random bits, so a fast hash is enough and lets us look it up directly.
    return hashlib.sha256(key.encode()).hexdigest()


def create_api_key(engine: Engine, tenant_id: int, name: str) -> dict[str, int | str]:
    """Only the hash is stored; the returned key is the one time anyone sees it."""
    key = "tpk_" + secrets.token_urlsafe(32)
    with Session(engine) as session, session.begin():
        row = ApiKey(tenant_id=tenant_id, name=name, key_hash=_key_hash(key))
        session.add(row)
        session.flush()
        return {"id": row.id, "name": name, "key": key}


def require_api_key(request: Request, x_api_key: Annotated[str, Header()] = "") -> int:
    """Returns the key's tenant id."""
    with Session(request.app.state.engine) as session:
        tenant_id = session.scalar(
            select(ApiKey.tenant_id).where(ApiKey.key_hash == _key_hash(x_api_key))
        )
    if not x_api_key or tenant_id is None:
        raise HTTPException(401, "Missing or wrong X-API-Key header")
    return tenant_id


Reviewer = Annotated[AuthUser, Depends(require_reviewer)]
Admin = Annotated[AuthUser, Depends(require_admin)]
ApiKeyTenant = Annotated[int, Depends(require_api_key)]
