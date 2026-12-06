"""SQL operations for inventory checkout transactions."""

from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.orm import Session, selectinload

from app.models import Book, Loan, User


class LoanRepository:
    """Perform inventory and loan SQL statements inside one service transaction."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def user_exists(self, user_id: int) -> bool:
        """Check that the reader exists before attempting checkout."""

        return self._session.get(User, user_id) is not None

    def book_exists(self, book_id: int) -> bool:
        """Check that the book exists before reporting an availability conflict."""

        return self._session.get(Book, book_id) is not None

    def decrement_if_available(self, book_id: int) -> bool:
        """Atomically reserve one copy, preventing concurrent oversubscription."""

        result = self._session.execute(
            update(Book)
            .where(Book.id == book_id, Book.available_copies > 0)
            .values(available_copies=Book.available_copies - 1)
            .returning(Book.id)
        )
        return result.scalar_one_or_none() is not None

    def create(self, book_id: int, user_id: int, loaned_at: datetime, due_at: datetime) -> Loan:
        """Add a loan row to the active transaction."""

        loan = Loan(
            book_id=book_id,
            user_id=user_id,
            loaned_at=loaned_at,
            due_at=due_at,
        )
        self._session.add(loan)
        self._session.flush()
        return loan

    def get(self, loan_id: int) -> Loan | None:
        return self._session.scalar(
            select(Loan)
            .options(selectinload(Loan.book), selectinload(Loan.user))
            .where(Loan.id == loan_id)
        )

    def list(self) -> list[Loan]:
        statement = select(Loan).options(selectinload(Loan.book), selectinload(Loan.user))
        return list(self._session.scalars(statement.order_by(Loan.id.desc())).all())

    def list_for_user(self, user_id: int) -> list[Loan]:
        statement = (
            select(Loan)
            .options(selectinload(Loan.book), selectinload(Loan.user))
            .where(Loan.user_id == user_id)
            .order_by(Loan.id.desc())
        )
        return list(self._session.scalars(statement).all())

    def mark_returned(self, loan_id: int, returned_at: datetime) -> int | None:
        result = self._session.execute(
            update(Loan)
            .where(Loan.id == loan_id, Loan.returned_at.is_(None))
            .values(returned_at=returned_at)
            .returning(Loan.book_id)
        )
        return result.scalar_one_or_none()

    def increment_available(self, book_id: int) -> None:
        self._session.execute(
            update(Book)
            .where(Book.id == book_id, Book.available_copies < Book.total_copies)
            .values(available_copies=Book.available_copies + 1)
        )
