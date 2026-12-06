"""Schemas shared by API resources."""

from typing import Any, Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field


class PageParams(BaseModel):
    """Validated pagination parameters, supplied through a FastAPI dependency."""

    page: int = Field(default=1, ge=1, description="One-based page number")
    size: int = Field(default=20, ge=1, le=100, description="Page size (1–100)")


T = TypeVar("T")


class Page(BaseModel, Generic[T]):
    """Standard collection envelope."""

    items: list[T]
    total: int = Field(ge=0)
    page: int = Field(ge=1)
    size: int = Field(ge=1, le=100)


class ErrorDetail(BaseModel):
    """Public error envelope; never exposes Python exception text."""

    code: str
    message: str
    details: dict[str, Any] = Field(default_factory=dict)


class ErrorResponse(BaseModel):
    error: ErrorDetail


class ReadSchema(BaseModel):
    """Base config for response models."""

    model_config = ConfigDict(from_attributes=True, extra="ignore")
