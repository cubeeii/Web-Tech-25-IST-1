"""SQLite-backed isolated API fixtures for fast contract and query-count tests."""

from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import create_app
from app.models import Author, Base, Book, BookGenre, Genre, User

TestDatabase = tuple[Engine, sessionmaker[Session]]


@pytest.fixture
def database() -> Iterator[TestDatabase]:
    """Create an isolated SQLite schema and seed a small deterministic catalog."""

    engine = create_engine(
        "sqlite+pysqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection: Any, _: Any) -> None:
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    with factory.begin() as session:
        martin = Author(name="Robert C. Martin", biography="Software engineer", birth_year=1952)
        leguin = Author(name="Ursula K. Le Guin", biography="Novelist", birth_year=1929)
        technology = Genre(slug="technology", name="Technology")
        fantasy = Genre(slug="fantasy", name="Fantasy")
        user = User(email="reader@example.test", full_name="Alex Reader")
        session.add_all([martin, leguin, technology, fantasy, user])
        session.flush()
        clean_code = Book(
            author_id=martin.id,
            title="Clean Code",
            isbn="9780132350884",
            published_year=2008,
            pages=464,
            total_copies=2,
            available_copies=1,
        )
        earthsea = Book(
            author_id=leguin.id,
            title="A Wizard of Earthsea",
            isbn="9780547773742",
            published_year=1968,
            pages=205,
            total_copies=1,
            available_copies=0,
        )
        session.add_all([clean_code, earthsea])
        session.flush()
        session.add_all(
            [BookGenre(book=clean_code, genre=technology), BookGenre(book=earthsea, genre=fantasy)]
        )
    yield engine, factory
    engine.dispose()


@pytest.fixture
def client(database: TestDatabase) -> Iterator[TestClient]:
    """Provide the API using the per-test database session factory."""

    _, factory = database
    with TestClient(create_app(session_factory=factory)) as test_client:
        yield test_client
