"""End-to-end contract checks for the in-memory BookNest API."""

from app.main import create_app
from fastapi.testclient import TestClient

client = TestClient(create_app())


def test_health_and_paginated_filters() -> None:
    assert client.get("/health").json() == {"status": "ok"}
    response = client.get("/api/v1/books?q=clean&genre=technology&page=1&size=1")
    assert response.status_code == 200
    assert response.json()["items"][0]["title"] == "Clean Code"
    assert response.json()["total"] == 1
    assert response.headers["x-process-time-ms"]


def test_numeric_sort_and_invalid_query_validation() -> None:
    response = client.get("/api/v1/books?sort=-published_year")
    assert response.status_code == 200
    years = [book["published_year"] for book in response.json()["items"]]
    assert years == sorted(years, reverse=True)
    assert client.get("/api/v1/books?genre=not-a-genre").status_code == 422
    assert client.get("/api/v1/authors?page=0").status_code == 422


def test_book_crud_and_status_codes() -> None:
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
    assert "internal_revision" not in created.json()

    duplicate = client.post("/api/v1/books", json=payload)
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["details"]["field"] == "isbn"

    invalid = client.post("/api/v1/books", json={**payload, "pages": 0})
    assert invalid.status_code == 422
    assert invalid.json()["error"]["details"]["fields"][0]["field"] == "pages"

    detail = client.get(f"/api/v1/books/{book_id}")
    assert detail.status_code == 200
    updated = client.patch(f"/api/v1/books/{book_id}", json={"available": False})
    assert updated.status_code == 200
    assert updated.json()["available"] is False

    deleted = client.delete(f"/api/v1/books/{book_id}")
    assert deleted.status_code == 204
    assert deleted.content == b""
    assert client.get(f"/api/v1/books/{book_id}").status_code == 404


def test_authors_crud_and_nested_books() -> None:
    listing = client.get("/api/v1/authors?page=1&size=1")
    assert listing.status_code == 200
    assert listing.json()["size"] == 1
    assert client.get("/api/v1/authors/1/books").json()[0]["author_id"] == 1

    created = client.post("/api/v1/authors", json={"name": "  New   Author  "})
    assert created.status_code == 201
    author_id = created.json()["id"]
    assert created.json()["name"] == "New Author"
    assert (
        client.patch(f"/api/v1/authors/{author_id}", json={"nationality": "Canadian"}).status_code
        == 200
    )
    assert client.delete(f"/api/v1/authors/{author_id}").status_code == 204

    duplicate = client.post("/api/v1/authors", json={"name": "Robert C. Martin"})
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["details"]["field"] == "name"
    invalid = client.post("/api/v1/authors", json={"name": " "})
    assert invalid.status_code == 422


def test_book_and_author_not_found_and_author_conflict() -> None:
    assert client.get("/api/v1/books/9999").status_code == 404
    assert client.get("/api/v1/authors/9999").status_code == 404
    assert client.get("/api/v1/authors/9999/books").status_code == 404
    conflict = client.delete("/api/v1/authors/1")
    assert conflict.status_code == 409
    assert conflict.json()["error"]["code"] == "author_has_books"


def test_openapi_contains_documented_resources() -> None:
    schema = client.get("/openapi.json").json()
    assert "/api/v1/books" in schema["paths"]
    assert "/api/v1/authors/{author_id}/books" in schema["paths"]
    assert schema["paths"]["/api/v1/books"]["post"]["responses"]["201"]
