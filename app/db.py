"""Request-scoped SQLAlchemy session dependency and engine construction."""

from collections.abc import Generator

from fastapi import Request
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import settings

SessionFactory = sessionmaker[Session]


def build_session_factory(database_url: str | None = None) -> tuple[Engine, SessionFactory]:
    """Create one engine and a non-expiring session factory for an app instance."""

    engine = create_engine(
        database_url or settings.database_url,
        echo=settings.sql_echo,
        pool_pre_ping=True,
    )
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    return engine, factory


def get_db(request: Request) -> Generator[Session, None, None]:
    """Yield one database session per request and always close it afterward."""

    factory: SessionFactory = request.app.state.session_factory
    with factory() as session:
        yield session
