"""FastAPI application entrypoint."""

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.config import settings
from app.core.errors import (
    ApiError,
    api_error_handler,
    http_error_handler,
    validation_error_handler,
)
from app.core.middleware import request_timing_middleware
from app.db import SessionFactory, build_session_factory
from app.routers import auth, authors, books, loans


def create_app(
    session_factory: SessionFactory | None = None,
    database_url: str | None = None,
) -> FastAPI:
    """Build the PostgreSQL-backed API with an injectable factory for isolated tests."""

    engine = None
    if session_factory is None:
        engine, session_factory = build_session_factory(database_url)
    application = FastAPI(
        title=settings.title,
        version=settings.version,
        description="PostgreSQL-backed REST API for the BookNest books, authors and loans catalog.",
    )
    application.state.database_engine = engine
    application.state.session_factory = session_factory
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )
    application.middleware("http")(request_timing_middleware)
    application.add_exception_handler(ApiError, api_error_handler)
    application.add_exception_handler(RequestValidationError, validation_error_handler)
    application.add_exception_handler(StarletteHTTPException, http_error_handler)
    application.include_router(books.router, prefix=settings.api_prefix)
    application.include_router(authors.router, prefix=settings.api_prefix)
    application.include_router(loans.router, prefix=settings.api_prefix)
    application.include_router(auth.router, prefix=settings.api_prefix)
    if engine is not None:
        application.add_event_handler("shutdown", engine.dispose)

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
