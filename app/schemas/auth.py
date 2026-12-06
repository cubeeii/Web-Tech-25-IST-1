"""Authentication request and response schemas."""

from datetime import datetime
from enum import StrEnum

from pydantic import EmailStr, Field, field_validator

from app.schemas.common import ReadSchema


class UserRole(StrEnum):
    MEMBER = "member"
    LIBRARIAN = "librarian"


class UserRegister(ReadSchema):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=160)
    password: str = Field(min_length=8, max_length=72)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().casefold()

    @field_validator("full_name")
    @classmethod
    def normalize_full_name(cls, value: str) -> str:
        normalized = " ".join(value.split())
        if len(normalized) < 2:
            raise ValueError("Name must contain at least two non-space characters")
        return normalized

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, value: str) -> str:
        if not any(character.isalpha() for character in value):
            raise ValueError("Password must contain a letter")
        if not any(character.isdigit() for character in value):
            raise ValueError("Password must contain a digit")
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Password must be at most 72 UTF-8 bytes")
        return value


class UserRead(ReadSchema):
    id: int
    email: EmailStr
    full_name: str
    role: UserRole
    is_active: bool
    created_at: datetime


class TokenPair(ReadSchema):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshRequest(ReadSchema):
    refresh_token: str
