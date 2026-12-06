"""Contract checks for PostgreSQL-backed BookNest routes using SQLite fixtures."""

from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, event, inspect, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.core.security import decode_token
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


def test_book_crud_and_status_codes(client: TestClient, librarian_headers: dict[str, str]) -> None:
    payload = {
        "title": "The Pragmatic Programmer",
        "author_id": 1,
        "isbn": "9780135957059",
        "genre": "technology",
        "published_year": 2019,
        "pages": 352,
        "available": True,
    }
    created = client.post("/api/v1/books", json=payload, headers=librarian_headers)
    assert created.status_code == 201
    book_id = created.json()["id"]
    assert created.json()["available"] is True

    duplicate = client.post("/api/v1/books", json=payload, headers=librarian_headers)
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["details"]["field"] == "isbn"

    invalid = client.post("/api/v1/books", json={**payload, "pages": 0}, headers=librarian_headers)
    assert invalid.status_code == 422
    assert invalid.json()["error"]["details"]["fields"][0]["field"] == "pages"

    assert client.get(f"/api/v1/books/{book_id}").status_code == 200
    updated = client.patch(
        f"/api/v1/books/{book_id}", json={"available": False}, headers=librarian_headers
    )
    assert updated.status_code == 200
    assert updated.json()["available"] is False
    assert client.delete(f"/api/v1/books/{book_id}", headers=librarian_headers).status_code == 204
    assert client.get(f"/api/v1/books/{book_id}").status_code == 404


def test_author_crud_and_nested_books(
    client: TestClient, librarian_headers: dict[str, str]
) -> None:
    listing = client.get("/api/v1/authors?page=1&size=1")
    assert listing.status_code == 200
    assert listing.json()["size"] == 1
    assert client.get("/api/v1/authors/1/books").json()[0]["author_id"] == 1

    created = client.post(
        "/api/v1/authors", json={"name": "  New   Author  "}, headers=librarian_headers
    )
    assert created.status_code == 201
    author_id = created.json()["id"]
    assert created.json()["name"] == "New Author"
    assert client.patch(
        f"/api/v1/authors/{author_id}",
        json={"nationality": "Canadian"},
        headers=librarian_headers,
    ).status_code == 200
    assert client.delete(
        f"/api/v1/authors/{author_id}", headers=librarian_headers
    ).status_code == 204

    duplicate = client.post(
        "/api/v1/authors", json={"name": "Robert C. Martin"}, headers=librarian_headers
    )
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["details"]["field"] == "name"
    assert client.post(
        "/api/v1/authors", json={"name": " "}, headers=librarian_headers
    ).status_code == 422
    assert client.delete("/api/v1/authors/1", headers=librarian_headers).status_code == 409


def test_checkout_is_atomic_and_conflicts_when_unavailable(
    client: TestClient, database: TestDatabase, member_headers: dict[str, str]
) -> None:
    checkout = client.post("/api/v1/loans", json={"book_id": 1}, headers=member_headers)
    assert checkout.status_code == 201
    assert checkout.json()["book_id"] == 1
    unavailable = client.post("/api/v1/loans", json={"book_id": 1}, headers=member_headers)
    assert unavailable.status_code == 409
    no_copies = client.post("/api/v1/loans", json={"book_id": 2}, headers=member_headers)
    assert no_copies.status_code == 409
    missing_book = client.post("/api/v1/loans", json={"book_id": 999}, headers=member_headers)
    assert missing_book.status_code == 404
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
        assert {"password_hash", "role", "is_active"}.issubset(
            {column["name"] for column in inspector.get_columns("users")}
        )
        assert "uq_users_email_lower" in {
            index["name"] for index in inspector.get_indexes("users")
        }
        assert "ix_books_author_year" in {index["name"] for index in inspector.get_indexes("books")}

        command.downgrade(config, "-1")
        assert "ix_books_author_year" in {
            index["name"] for index in inspect(engine).get_indexes("books")
        }
        assert not {"password_hash", "role", "is_active"}.intersection(
            {column["name"] for column in inspect(engine).get_columns("users")}
        )
        command.upgrade(config, "head")
        assert "ix_loans_overdue" in {
            index["name"] for index in inspect(engine).get_indexes("loans")
        }
        assert "uq_users_email_lower" in {
            index["name"] for index in inspect(engine).get_indexes("users")
        }
    finally:
        engine.dispose()


def test_openapi_contains_database_resources(client: TestClient) -> None:
    schema = client.get("/openapi.json").json()
    assert "/api/v1/books" in schema["paths"]
    assert "/api/v1/authors/{author_id}/books" in schema["paths"]
    assert schema["paths"]["/api/v1/loans"]["post"]["responses"]["409"]
    assert "/api/v1/auth/register" in schema["paths"]
    assert "/api/v1/auth/token" in schema["paths"]
    assert "/api/v1/auth/refresh" in schema["paths"]


def test_auth_register_login_refresh_and_safe_user_response(client: TestClient) -> None:
    registered = client.post(
        "/api/v1/auth/register",
        json={
            "email": "New.Reader@example.test",
            "full_name": "  New Reader ",
            "password": "Reader1234",
        },
    )
    assert registered.status_code == 201
    assert registered.json()["email"] == "new.reader@example.test"
    assert registered.json()["role"] == "member"
    assert "password_hash" not in registered.json()
    duplicate = client.post(
        "/api/v1/auth/register",
        json={
            "email": "new.reader@example.test",
            "full_name": "New Reader",
            "password": "Reader1234",
        },
    )
    assert duplicate.status_code == 409
    weak_password = client.post(
        "/api/v1/auth/register",
        json={"email": "weak@example.test", "full_name": "Weak", "password": "allletters"},
    )
    assert weak_password.status_code == 422

    login_response = client.post(
        "/api/v1/auth/token", data={"username": "new.reader@example.test", "password": "Reader1234"}
    )
    assert login_response.status_code == 200
    pair = login_response.json()
    claims = decode_token(pair["access_token"], "access")
    assert set(claims) == {"sub", "role", "exp", "iat", "type"}
    headers = {"Authorization": f"Bearer {pair['access_token']}"}
    current_user = client.get("/api/v1/auth/me", headers=headers)
    assert current_user.status_code == 200
    assert "password_hash" not in current_user.json()

    refreshed = client.post("/api/v1/auth/refresh", json={"refresh_token": pair["refresh_token"]})
    assert refreshed.status_code == 200
    assert decode_token(refreshed.json()["access_token"], "access")["sub"] == claims["sub"]
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": "invalid"}).status_code == 401

    wrong_password = client.post(
        "/api/v1/auth/token", data={"username": "new.reader@example.test", "password": "Wrong1234"}
    ).json()
    unknown_user = client.post(
        "/api/v1/auth/token", data={"username": "missing@example.test", "password": "Wrong1234"}
    ).json()
    assert wrong_password["error"]["message"] == unknown_user["error"]["message"]


def test_role_matrix_for_catalog_writes(
    client: TestClient, member_headers: dict[str, str], librarian_headers: dict[str, str]
) -> None:
    payload = {
        "title": "The Dispossessed",
        "author_id": 2,
        "isbn": "9780061054884",
        "genre": "technology",
        "published_year": 1974,
        "pages": 387,
        "available": True,
    }
    assert client.post("/api/v1/books", json=payload).status_code == 401
    assert client.post("/api/v1/books", json=payload, headers=member_headers).status_code == 403
    assert client.post("/api/v1/books", json=payload, headers=librarian_headers).status_code == 201
    assert client.get("/api/v1/books").status_code == 200
    assert client.patch("/api/v1/books/1", json={"pages": 500}).status_code == 401
    assert client.patch(
        "/api/v1/books/1", json={"pages": 500}, headers=member_headers
    ).status_code == 403
    assert client.patch(
        "/api/v1/books/1", json={"pages": 500}, headers=librarian_headers
    ).status_code == 200
    assert client.delete("/api/v1/books/2").status_code == 401
    assert client.delete("/api/v1/books/2", headers=member_headers).status_code == 403
    assert client.delete("/api/v1/books/2", headers=librarian_headers).status_code == 204
    assert client.post("/api/v1/authors", json={"name": "Guest Author"}).status_code == 401
    assert client.post(
        "/api/v1/authors", json={"name": "Guest Author"}, headers=member_headers
    ).status_code == 403


def test_loan_object_is_hidden_from_other_members_and_returned_by_owner(
    client: TestClient,
    member_headers: dict[str, str],
    second_member_headers: dict[str, str],
    librarian_headers: dict[str, str],
) -> None:
    created = client.post("/api/v1/loans", json={"book_id": 1}, headers=member_headers)
    assert created.status_code == 201
    loan_id = created.json()["id"]
    assert len(client.get("/api/v1/loans/mine", headers=member_headers).json()) == 1
    assert client.get("/api/v1/loans/mine", headers=second_member_headers).json() == []
    assert client.get(f"/api/v1/loans/{loan_id}", headers=second_member_headers).status_code == 404
    assert client.get(f"/api/v1/loans/{loan_id}", headers=librarian_headers).status_code == 200
    assert client.get("/api/v1/loans", headers=member_headers).status_code == 403
    assert client.get("/api/v1/loans").status_code == 401
    assert client.patch(
        f"/api/v1/loans/{loan_id}/return", headers=second_member_headers
    ).status_code == 404
    returned = client.patch(f"/api/v1/loans/{loan_id}/return", headers=member_headers)
    assert returned.status_code == 200
    assert returned.json()["returned_at"] is not None
    already_returned = client.patch(
        f"/api/v1/loans/{loan_id}/return", headers=member_headers
    )
    assert already_returned.status_code == 409


def test_cors_only_allows_configured_frontend_origins(client: TestClient) -> None:
    allowed = client.options(
        "/api/v1/books",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
        },
    )
    denied = client.options(
        "/api/v1/books",
        headers={
            "Origin": "https://attacker.example",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert allowed.headers["access-control-allow-origin"] == "http://localhost:5173"
    assert "access-control-allow-origin" not in denied.headers
