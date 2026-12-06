"""FastAPI dependencies for request-scoped repository access."""

from fastapi import Request

from app.repositories.authors import AuthorRepository
from app.repositories.books import BookRepository


def get_book_repository(request: Request) -> BookRepository:
    """Return the book repository for this application instance."""

    return request.app.state.book_repository


def get_author_repository(request: Request) -> AuthorRepository:
    """Return the author repository for this application instance."""

    return request.app.state.author_repository
