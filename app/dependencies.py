"""Shared API dependencies."""

from typing import Annotated

from fastapi import Depends

from app.core.pagination import get_pagination
from app.schemas.common import PageParams

Pagination = Annotated[PageParams, Depends(get_pagination)]
