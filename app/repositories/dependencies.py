"""FastAPI providers for request-scoped business services."""

from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.services.auth import AuthService
from app.services.authors import AuthorService
from app.services.books import BookService
from app.services.loans import LoanService


DatabaseSession = Annotated[Session, Depends(get_db)]


def get_book_service(session: DatabaseSession) -> BookService:
    """Build the book service around this request's database session."""

    return BookService(session)


def get_author_service(session: DatabaseSession) -> AuthorService:
    """Build the author service around this request's database session."""

    return AuthorService(session)


def get_loan_service(session: DatabaseSession) -> LoanService:
    """Build the loan service around this request's database session."""

    return LoanService(session)


def get_auth_service(session: DatabaseSession) -> AuthService:
    """Build the authentication service around the request's database session."""

    return AuthService(session)
