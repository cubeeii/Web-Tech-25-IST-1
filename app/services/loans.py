"""Checkout rules implemented as one atomic inventory transaction."""

from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.models import Loan
from app.repositories.loans import LoanRepository


class LoanService:
    """Reserve a copy and create its loan row in the same transaction."""

    def __init__(self, session: Session) -> None:
        self._session = session
        self._loans = LoanRepository(session)

    def checkout(self, book_id: int, user_id: int) -> dict[str, Any]:
        if not self._loans.user_exists(user_id):
            raise ApiError(
                404,
                "user_not_found",
                f"User {user_id} was not found",
                {"field": "user_id"},
            )
        if not self._loans.book_exists(book_id):
            raise ApiError(
                404,
                "book_not_found",
                f"Book {book_id} was not found",
                {"field": "book_id"},
            )

        now = datetime.now(timezone.utc)
        try:
            if not self._loans.decrement_if_available(book_id):
                self._session.rollback()
                raise ApiError(
                    409,
                    "book_unavailable",
                    "No copies of this book are currently available",
                    {"field": "book_id", "book_id": book_id},
                )
            loan = self._loans.create(book_id, user_id, now, now + timedelta(days=14))
            self._session.commit()
        except ApiError:
            raise
        except Exception:
            self._session.rollback()
            raise
        return {
            "id": loan.id,
            "book_id": loan.book_id,
            "user_id": loan.user_id,
            "loaned_at": loan.loaned_at,
            "due_at": loan.due_at,
            "returned_at": loan.returned_at,
        }

    def list_all(self) -> list[Loan]:
        return self._loans.list()

    def list_for_user(self, user_id: int) -> list[Loan]:
        return self._loans.list_for_user(user_id)

    def return_loan(self, loan_id: int) -> dict[str, Any]:
        loan = self._loans.get(loan_id)
        if loan is None:
            raise ApiError(404, "loan_not_found", "Loan not found")
        if loan.returned_at is not None:
            raise ApiError(409, "loan_already_returned", "This loan has already been returned")
        returned_at = datetime.now(timezone.utc)
        try:
            book_id = self._loans.mark_returned(loan_id, returned_at)
            if book_id is None:
                self._session.rollback()
                raise ApiError(409, "loan_already_returned", "This loan has already been returned")
            self._loans.increment_available(book_id)
            self._session.commit()
        except Exception:
            self._session.rollback()
            raise
        loan.returned_at = returned_at
        return {
            "id": loan.id,
            "book_id": loan.book_id,
            "user_id": loan.user_id,
            "loaned_at": loan.loaned_at,
            "due_at": loan.due_at,
            "returned_at": returned_at,
        }
