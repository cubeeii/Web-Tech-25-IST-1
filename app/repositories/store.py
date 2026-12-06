"""Isolated in-memory data store, created per application instance."""

from dataclasses import dataclass, field
from threading import RLock
from typing import Any


@dataclass(slots=True)
class InMemoryStore:
    """Data and ID counters are owned by an app instance, not module globals."""

    authors: dict[int, dict[str, Any]] = field(default_factory=dict)
    books: dict[int, dict[str, Any]] = field(default_factory=dict)
    next_author_id: int = 1
    next_book_id: int = 1
    lock: RLock = field(default_factory=RLock)

    @classmethod
    def seeded(cls) -> "InMemoryStore":
        """Return an isolated store with a small Swagger-friendly sample catalog."""

        store = cls()
        store.authors = {
            1: {
                "id": 1,
                "name": "Robert C. Martin",
                "biography": "Software engineer and author.",
                "birth_year": 1952,
                "nationality": "American",
                "internal_revision": 1,
            },
            2: {
                "id": 2,
                "name": "Ursula K. Le Guin",
                "biography": "American author known for speculative fiction.",
                "birth_year": 1929,
                "nationality": "American",
                "internal_revision": 1,
            },
        }
        store.books = {
            1: {
                "id": 1,
                "title": "Clean Code",
                "author_id": 1,
                "isbn": "9780132350884",
                "genre": "technology",
                "published_year": 2008,
                "pages": 464,
                "available": True,
                "internal_revision": 1,
            },
            2: {
                "id": 2,
                "title": "A Wizard of Earthsea",
                "author_id": 2,
                "isbn": "9780547773742",
                "genre": "fantasy",
                "published_year": 1968,
                "pages": 205,
                "available": False,
                "internal_revision": 1,
            },
        }
        store.next_author_id = 3
        store.next_book_id = 3
        return store
