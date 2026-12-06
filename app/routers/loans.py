"""Authenticated book checkout, loan ownership and return endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.core.auth import LoanAccess, Member, require_role
from app.models import User
from app.repositories.dependencies import get_loan_service
from app.schemas.auth import UserRole
from app.schemas.common import ErrorResponse, LoanCreate, LoanRead
from app.services.loans import LoanService

router = APIRouter(prefix="/loans", tags=["loans"])
LoanSvc = Annotated[LoanService, Depends(get_loan_service)]
Librarian = Annotated[User, Depends(require_role(UserRole.LIBRARIAN))]


@router.post(
    "",
    response_model=LoanRead,
    status_code=status.HTTP_201_CREATED,
    summary="Check out an available book copy",
    description="Checks out one available copy for the authenticated member.",
    responses={
        401: {"model": ErrorResponse, "description": "Authentication required"},
        403: {"model": ErrorResponse, "description": "Member role required"},
        404: {"model": ErrorResponse, "description": "Book not found"},
        409: {"model": ErrorResponse, "description": "No available copies remain"},
        422: {"model": ErrorResponse, "description": "Invalid checkout payload"},
    },
)
def checkout_book(payload: LoanCreate, service: LoanSvc, user: Member) -> dict[str, object]:
    return service.checkout(payload.book_id, user.id)


@router.get(
    "/mine",
    response_model=list[LoanRead],
    status_code=status.HTTP_200_OK,
    summary="List the current member's loans",
    responses={401: {"model": ErrorResponse, "description": "Authentication required"}},
)
def list_my_loans(service: LoanSvc, user: Member) -> list[object]:
    return service.list_for_user(user.id)


@router.get(
    "",
    response_model=list[LoanRead],
    status_code=status.HTTP_200_OK,
    summary="List all loans (librarian)",
    responses={
        401: {"model": ErrorResponse, "description": "Authentication required"},
        403: {"model": ErrorResponse, "description": "Librarian role required"},
    },
)
def list_loans(service: LoanSvc, _: Librarian) -> list[object]:
    return service.list_all()


@router.get(
    "/{loan_id}",
    response_model=LoanRead,
    status_code=status.HTTP_200_OK,
    summary="Get a loan owned by the current member or visible to a librarian",
    responses={
        401: {"model": ErrorResponse, "description": "Authentication required"},
        404: {"model": ErrorResponse, "description": "Loan not found or not visible"},
    },
)
def get_loan(loan: LoanAccess) -> object:
    return loan


@router.patch(
    "/{loan_id}/return",
    response_model=LoanRead,
    status_code=status.HTTP_200_OK,
    summary="Return an owned loan",
    responses={
        401: {"model": ErrorResponse, "description": "Authentication required"},
        404: {"model": ErrorResponse, "description": "Loan not found or not visible"},
        409: {"model": ErrorResponse, "description": "Loan already returned"},
    },
)
def return_loan(loan: LoanAccess, service: LoanSvc) -> dict[str, object]:
    return service.return_loan(loan.id)
