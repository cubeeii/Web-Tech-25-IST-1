"""Password hashing and narrowly scoped HS256 access/refresh JWTs."""

from datetime import datetime, timedelta, timezone
from typing import Any, Literal

from jose import JWTError, jwt
from passlib.context import CryptContext
from passlib.exc import UnknownHashError

from app.config import settings
from app.schemas.auth import UserRole

ALGORITHM = "HS256"
ACCESS_TOKEN_TTL = timedelta(minutes=20)
REFRESH_TOKEN_TTL = timedelta(days=7)
password_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return password_context.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return password_context.verify(password, password_hash)
    except (UnknownHashError, ValueError, TypeError):
        return False


def create_token(
    subject: int,
    role: UserRole,
    token_type: Literal["access", "refresh"],
) -> str:
    now = datetime.now(timezone.utc)
    ttl = ACCESS_TOKEN_TTL if token_type == "access" else REFRESH_TOKEN_TTL
    claims = {
        "sub": str(subject),
        "role": role.value,
        "exp": now + ttl,
        "iat": now,
        "type": token_type,
    }
    return jwt.encode(claims, settings.secret_key.get_secret_value(), algorithm=ALGORITHM)


def decode_token(token: str, expected_type: Literal["access", "refresh"]) -> dict[str, Any]:
    claims = jwt.decode(
        token,
        settings.secret_key.get_secret_value(),
        algorithms=[ALGORITHM],
        options={"require_exp": True, "require_iat": True, "require_sub": True},
    )
    if claims.get("type") != expected_type:
        raise JWTError("Unexpected token type")
    if claims.get("role") not in {role.value for role in UserRole}:
        raise JWTError("Unexpected role")
    return claims
