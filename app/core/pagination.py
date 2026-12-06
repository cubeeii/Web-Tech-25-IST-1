"""Reusable validated pagination dependency."""

from typing import Annotated

from fastapi import Query

from app.schemas.common import PageParams


def get_pagination(
    page: Annotated[int, Query(ge=1, description="One-based page number")] = 1,
    size: Annotated[int, Query(ge=1, le=100, description="Items per page (1–100)")] = 20,
) -> PageParams:
    """Provide validated pagination for both collection routers."""

    return PageParams(page=page, size=size)
