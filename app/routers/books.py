"""REST endpoints for book CRUD and collection queries."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response, status

from app.core.auth import require_role
from app.core.pagination import get_pagination
from app.models import User
from app.repositories.dependencies import get_book_service
from app.schemas.auth import UserRole
from app.schemas.books import BookCreate, BookPage, BookRead, BookUpdate, Genre, Sort
from app.schemas.common import ErrorResponse, PageParams
from app.services.books import BookService

router = APIRouter(prefix="/books", tags=["books"])
BookRepo = Annotated[BookService, Depends(get_book_service)]
Librarian = Annotated[User, Depends(require_role(UserRole.LIBRARIAN))]
Pagination = Annotated[PageParams, Depends(get_pagination)]
ERROR_RESPONSES = {
    404: {"model": ErrorResponse, "description": "Book or referenced author not found"},
    409: {"model": ErrorResponse, "description": "ISBN already exists"},
    422: {"model": ErrorResponse, "description": "Request or query validation failed"},
}
AUTH_ERRORS = {
    401: {"model": ErrorResponse, "description": "Authentication required"},
    403: {"model": ErrorResponse, "description": "Librarian role required"},
}


@router.get(
    "",
    response_model=BookPage,
    status_code=status.HTTP_200_OK,
    summary="List books",
    description=(
        "Filter and paginate books. The response uses a stable items/total/page/size envelope."
    ),
    responses={422: ERROR_RESPONSES[422]},
)
def list_books(
    repository: BookRepo,
    pagination: Pagination,
    q: Annotated[str | None, Query(max_length=120, description="Search title and author")] = None,
    genre: Annotated[Genre | None, Query(description="Filter by a supported book genre")] = None,
    available_only: Annotated[bool, Query(description="Return only available books")] = False,
    sort: Sort = "title",
) -> dict[str, object]:
    """Return the requested page of filtered and sorted books."""

    return repository.list(pagination, q, genre, available_only, sort)


@router.get(
    "/{book_id}",
    response_model=BookRead,
    status_code=status.HTTP_200_OK,
    summary="Get a book",
    responses={404: ERROR_RESPONSES[404], 422: ERROR_RESPONSES[422]},
)
def get_book(book_id: int, repository: BookRepo) -> dict[str, object]:
    """Read a single book by its integer identifier."""

    return repository.get(book_id)


@router.post(
    "",
    response_model=BookRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a book",
    description=(
        "Creates a book after Pydantic validation; ISBN values must be valid ISBN-10 or ISBN-13."
    ),
    responses={
        **AUTH_ERRORS,
        404: ERROR_RESPONSES[404],
        409: ERROR_RESPONSES[409],
        422: ERROR_RESPONSES[422],
    },
)
def create_book(payload: BookCreate, repository: BookRepo, _: Librarian) -> dict[str, object]:
    """Create and return the new public book representation."""

    return repository.create(payload)


@router.patch(
    "/{book_id}",
    response_model=BookRead,
    status_code=status.HTTP_200_OK,
    summary="Partially update a book",
    description="Only request fields explicitly provided by the client are changed.",
    responses={
        **AUTH_ERRORS,
        404: ERROR_RESPONSES[404],
        409: ERROR_RESPONSES[409],
        422: ERROR_RESPONSES[422],
    },
)
def update_book(
    book_id: int,
    payload: BookUpdate,
    repository: BookRepo,
    _: Librarian,
) -> dict[str, object]:
    """Apply only explicitly sent fields and return the updated book."""

    return repository.update(book_id, payload)


@router.delete(
    "/{book_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    response_model=None,
    summary="Delete a book",
    responses={**AUTH_ERRORS, 404: ERROR_RESPONSES[404], 422: ERROR_RESPONSES[422]},
)
def delete_book(book_id: int, repository: BookRepo, _: Librarian) -> Response:
    """Delete a book and return an empty 204 response."""

    repository.delete(book_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
