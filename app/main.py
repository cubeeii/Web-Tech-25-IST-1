"""FastAPI application entrypoint."""

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError

from app.config import settings
from app.core.errors import ApiError, api_error_handler, validation_error_handler
from app.core.middleware import request_timing_middleware
from app.repositories.authors import AuthorRepository
from app.repositories.books import BookRepository
from app.repositories.store import InMemoryStore
from app.routers import authors, books


def create_app(store: InMemoryStore | None = None) -> FastAPI:
    """Build an isolated FastAPI application, optionally with a test store."""

    application = FastAPI(
        title=settings.title,
        version=settings.version,
        description="In-memory REST API for the BookNest books and authors catalog.",
    )
    application.state.store = store or InMemoryStore.seeded()
    application.state.book_repository = BookRepository(application.state.store)
    application.state.author_repository = AuthorRepository(application.state.store)
    application.middleware("http")(request_timing_middleware)
    application.add_exception_handler(ApiError, api_error_handler)
    application.add_exception_handler(RequestValidationError, validation_error_handler)
    application.include_router(books.router, prefix=settings.api_prefix)
    application.include_router(authors.router, prefix=settings.api_prefix)

    @application.get(
        "/health",
        tags=["health"],
        summary="Health check",
        response_model=dict[str, str],
        status_code=200,
    )
    def health() -> dict[str, str]:
        """Report that the API process is ready."""

        return {"status": "ok"}

    return application


app = create_app()
