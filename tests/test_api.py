"""Contract checks for PostgreSQL-backed BookNest routes using SQLite fixtures."""

from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, event, inspect, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.models import Book

TestDatabase = tuple[Engine, sessionmaker[Session]]


def test_health_and_database_side_filtering(client: TestClient) -> None:
    assert client.get("/health").json() == {"status": "ok"}
    response = client.get("/api/v1/books?q=clean&genre=technology&page=1&size=1")
    assert response.status_code == 200
    assert response.json()["items"][0]["title"] == "Clean Code"
    assert response.json()["total"] == 1
    assert response.headers["x-process-time-ms"]
    assert client.get("/api/v1/books?available_only=true").json()["total"] == 1
    sorted_books = client.get("/api/v1/books?sort=-published_year").json()["items"]
    assert sorted_books[0]["title"] == "Clean Code"


def test_book_crud_and_status_codes(client: TestClient) -> None:
    payload = {
        "title": "The Pragmatic Programmer",
        "author_id": 1,
        "isbn": "9780135957059",
        "genre": "technology",
        "published_year": 2019,
        "pages": 352,
        "available": True,
    }
    created = client.post("/api/v1/books", json=payload)
    assert created.status_code == 201
    book_id = created.json()["id"]
    assert created.json()["available"] is True

    duplicate = client.post("/api/v1/books", json=payload)
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["details"]["field"] == "isbn"

    invalid = client.post("/api/v1/books", json={**payload, "pages": 0})
    assert invalid.status_code == 422
    assert invalid.json()["error"]["details"]["fields"][0]["field"] == "pages"

    assert client.get(f"/api/v1/books/{book_id}").status_code == 200
    updated = client.patch(f"/api/v1/books/{book_id}", json={"available": False})
    assert updated.status_code == 200
    assert updated.json()["available"] is False
    assert client.delete(f"/api/v1/books/{book_id}").status_code == 204
    assert client.get(f"/api/v1/books/{book_id}").status_code == 404


def test_author_crud_and_nested_books(client: TestClient) -> None:
    listing = client.get("/api/v1/authors?page=1&size=1")
    assert listing.status_code == 200
    assert listing.json()["size"] == 1
    assert client.get("/api/v1/authors/1/books").json()[0]["author_id"] == 1

    created = client.post("/api/v1/authors", json={"name": "  New   Author  "})
    assert created.status_code == 201
    author_id = created.json()["id"]
    assert created.json()["name"] == "New Author"
    assert client.patch(
        f"/api/v1/authors/{author_id}", json={"nationality": "Canadian"}
    ).status_code == 200
    assert client.delete(f"/api/v1/authors/{author_id}").status_code == 204

    duplicate = client.post("/api/v1/authors", json={"name": "Robert C. Martin"})
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["details"]["field"] == "name"
    assert client.post("/api/v1/authors", json={"name": " "}).status_code == 422
    assert client.delete("/api/v1/authors/1").status_code == 409


def test_checkout_is_atomic_and_conflicts_when_unavailable(
    client: TestClient, database: TestDatabase
) -> None:
    checkout = client.post("/api/v1/loans", json={"book_id": 1, "user_id": 1})
    assert checkout.status_code == 201
    assert checkout.json()["book_id"] == 1
    unavailable = client.post("/api/v1/loans", json={"book_id": 1, "user_id": 1})
    assert unavailable.status_code == 409
    no_copies = client.post("/api/v1/loans", json={"book_id": 2, "user_id": 1})
    assert no_copies.status_code == 409
    missing_book = client.post("/api/v1/loans", json={"book_id": 999, "user_id": 1})
    assert missing_book.status_code == 404
    missing_user = client.post("/api/v1/loans", json={"book_id": 1, "user_id": 999})
    assert missing_user.status_code == 404

    _, factory = database
    with factory() as session:
        book = session.get(Book, 1)
        assert book is not None
        assert book.available_copies == 0


def test_list_query_count_is_bounded(database: TestDatabase, client: TestClient) -> None:
    engine, _ = database
    statements: list[str] = []

    def collect_selects(
        _: Engine,
        __: object,
        statement: str,
        ___: object,
        ____: object,
        _____: bool,
    ) -> None:
        if statement.lstrip().upper().startswith("SELECT"):
            statements.append(statement)

    event.listen(engine, "before_cursor_execute", collect_selects)
    try:
        result = client.get("/api/v1/books?page=1&size=1")
        assert result.status_code == 200
        assert len(statements) <= 5
        assert len(result.json()["items"]) == 1
    finally:
        event.remove(engine, "before_cursor_execute", collect_selects)


def test_database_constraints_reject_invalid_inserts(database: TestDatabase) -> None:
    _, factory = database
    invalid: list[tuple[str, dict[str, object]]] = [
        (
            "INSERT INTO authors (name, biography) VALUES (:name, '')",
            {"name": " "},
        ),
        (
            "INSERT INTO books (author_id,title,isbn,published_year,pages,"
            "total_copies,available_copies) "
            "VALUES (999999,'No author','9780000000040',2020,100,1,1)",
            {},
        ),
        (
            "INSERT INTO books (author_id,title,isbn,published_year,pages,"
            "total_copies,available_copies) "
            "VALUES (1,'Bad stock','9780000000057',2020,100,1,2)",
            {},
        ),
    ]
    for statement, parameters in invalid:
        with factory() as session:
            try:
                with session.begin():
                    session.execute(text(statement), parameters)
            except IntegrityError:
                continue
            else:
                raise AssertionError(f"Expected the database to reject: {statement}")


def test_migrations_upgrade_head_and_downgrade_one(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    project_root = Path(__file__).resolve().parents[1]
    database_file = tmp_path / "migration-test.db"
    config = Config(str(project_root / "alembic.ini"))
    config.set_main_option("script_location", str(project_root / "migrations"))
    config.set_main_option("sqlalchemy.url", f"sqlite:///{database_file.as_posix()}")

    command.upgrade(config, "head")
    engine = create_engine(f"sqlite:///{database_file.as_posix()}")
    try:
        inspector = inspect(engine)
        assert {"authors", "books", "genres", "book_genres", "users", "profiles", "loans"}.issubset(
            inspector.get_table_names()
        )
        assert "ix_books_author_year" in {index["name"] for index in inspector.get_indexes("books")}

        command.downgrade(config, "-1")
        assert "ix_books_author_year" not in {
            index["name"] for index in inspect(engine).get_indexes("books")
        }
        command.upgrade(config, "head")
        assert "ix_loans_overdue" in {
            index["name"] for index in inspect(engine).get_indexes("loans")
        }
    finally:
        engine.dispose()


def test_openapi_contains_database_resources(client: TestClient) -> None:
    schema = client.get("/openapi.json").json()
    assert "/api/v1/books" in schema["paths"]
    assert "/api/v1/authors/{author_id}/books" in schema["paths"]
    assert schema["paths"]["/api/v1/loans"]["post"]["responses"]["409"]
