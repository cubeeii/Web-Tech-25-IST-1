"""REST endpoints for author CRUD and their books."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response, status

from app.core.pagination import get_pagination
from app.repositories.authors import AuthorRepository
from app.repositories.books import BookRepository
from app.repositories.dependencies import get_author_repository, get_book_repository
from app.schemas.authors import AuthorCreate, AuthorPage, AuthorRead, AuthorUpdate
from app.schemas.books import BookRead
from app.schemas.common import ErrorResponse, PageParams

router = APIRouter(prefix="/authors", tags=["authors"])
AuthorRepo = Annotated[AuthorRepository, Depends(get_author_repository)]
BookRepo = Annotated[BookRepository, Depends(get_book_repository)]
Pagination = Annotated[PageParams, Depends(get_pagination)]
NOT_FOUND = {"model": ErrorResponse, "description": "Author not found"}
CONFLICT = {"model": ErrorResponse, "description": "Duplicate author or author still has books"}
INVALID = {"model": ErrorResponse, "description": "Request or query validation failed"}


@router.get(
    "",
    response_model=AuthorPage,
    status_code=status.HTTP_200_OK,
    summary="List authors",
    description="Search and paginate authors using the shared pagination dependency.",
    responses={422: INVALID},
)
def list_authors(
    repository: AuthorRepo,
    pagination: Pagination,
    q: Annotated[str | None, Query(max_length=120, description="Search author names")] = None,
) -> dict[str, object]:
    """Return a page of authors."""

    return repository.list(pagination, q)


@router.get(
    "/{author_id}",
    response_model=AuthorRead,
    status_code=status.HTTP_200_OK,
    summary="Get an author",
    responses={404: NOT_FOUND, 422: INVALID},
)
def get_author(author_id: int, repository: AuthorRepo) -> dict[str, object]:
    """Read a single author."""

    return repository.get(author_id)


@router.post(
    "",
    response_model=AuthorRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create an author",
    responses={409: CONFLICT, 422: INVALID},
)
def create_author(payload: AuthorCreate, repository: AuthorRepo) -> dict[str, object]:
    """Create an author and return the public representation."""

    return repository.create(payload)


@router.patch(
    "/{author_id}",
    response_model=AuthorRead,
    status_code=status.HTTP_200_OK,
    summary="Partially update an author",
    description="Only fields explicitly provided by the client are updated.",
    responses={404: NOT_FOUND, 409: CONFLICT, 422: INVALID},
)
def update_author(
    author_id: int,
    payload: AuthorUpdate,
    repository: AuthorRepo,
) -> dict[str, object]:
    """Apply only the fields included in the PATCH request."""

    return repository.update(author_id, payload)


@router.delete(
    "/{author_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    response_model=None,
    summary="Delete an author",
    responses={404: NOT_FOUND, 409: CONFLICT, 422: INVALID},
)
def delete_author(author_id: int, repository: AuthorRepo) -> Response:
    """Delete an author that has no related books; return an empty 204."""

    repository.delete(author_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/{author_id}/books",
    response_model=list[BookRead],
    status_code=status.HTTP_200_OK,
    summary="List an author's books",
    responses={404: NOT_FOUND, 422: INVALID},
)
def list_author_books(
    author_id: int,
    authors: AuthorRepo,
    books: BookRepo,
) -> list[dict[str, object]]:
    """Return all books for an existing author."""

    authors.get(author_id)
    return books.by_author(author_id)
