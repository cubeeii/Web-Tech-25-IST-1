"""Checkout API for the transactional inventory operation."""

from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.repositories.dependencies import get_loan_service
from app.schemas.common import ErrorResponse, LoanCreate, LoanRead
from app.services.loans import LoanService

router = APIRouter(prefix="/loans", tags=["loans"])
LoanSvc = Annotated[LoanService, Depends(get_loan_service)]


@router.post(
    "",
    response_model=LoanRead,
    status_code=status.HTTP_201_CREATED,
    summary="Check out an available book copy",
    description=(
        "Atomically decrements available inventory and creates a 14-day loan in one transaction. "
        "Returns 409 when no copy is available."
    ),
    responses={
        404: {"model": ErrorResponse, "description": "Book or reader not found"},
        409: {"model": ErrorResponse, "description": "No available copies remain"},
        422: {"model": ErrorResponse, "description": "Invalid checkout payload"},
    },
)
def checkout_book(payload: LoanCreate, service: LoanSvc) -> dict[str, object]:
    """Create a loan without allowing concurrent checkouts to oversell stock."""

    return service.checkout(payload.book_id, payload.user_id)
