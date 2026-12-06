"""Book API contracts."""

from typing import Annotated, Literal

from pydantic import Field, field_validator

from app.schemas.common import ReadSchema

Genre = Literal[
    "fantasy",
    "science-fiction",
    "technology",
    "classic",
    "history",
    "other",
]
BookSort = Literal[
    "title",
    "-title",
    "published_year",
    "-published_year",
    "pages",
    "-pages",
    "genre,title",
    "-published_year,title",
]


def _validate_isbn(value: str) -> str:
    """Normalize and checksum ISBN-10/ISBN-13 values."""

    normalized = "".join(character for character in value if character not in " -")
    if len(normalized) == 13 and normalized.isdigit():
        checksum = sum(
            int(digit) * (1 if index % 2 == 0 else 3) for index, digit in enumerate(normalized[:12])
        )
        valid = (10 - checksum % 10) % 10 == int(normalized[-1])
    elif len(normalized) == 10 and normalized[:9].isdigit():
        final = normalized[-1]
        valid = final.isdigit() or final == "X"
        valid = (
            valid
            and sum(
                (10 - index) * (10 if digit == "X" else int(digit))
                for index, digit in enumerate(normalized)
            )
            % 11
            == 0
        )
    else:
        valid = False
    if not valid:
        raise ValueError("ISBN must be a valid ISBN-10 or ISBN-13")
    return normalized


class BookCreate(ReadSchema):
    """Fields required to create a book."""

    title: str = Field(min_length=1, max_length=180, examples=["Clean Code"])
    author_id: int = Field(gt=0, examples=[1])
    isbn: str = Field(min_length=10, max_length=17, examples=["978-0-13-235088-4"])
    genre: Genre = Field(examples=["technology"])
    published_year: int = Field(ge=1450, le=2100, examples=[2008])
    pages: int = Field(ge=1, le=10000, examples=[464])
    available: bool = Field(default=True, examples=[True])

    @field_validator("title")
    @classmethod
    def normalize_title(cls, value: str) -> str:
        normalized = " ".join(value.split())
        if not normalized:
            raise ValueError("Title must not be blank")
        return normalized

    @field_validator("isbn")
    @classmethod
    def validate_isbn(cls, value: str) -> str:
        return _validate_isbn(value)


class BookUpdate(ReadSchema):
    """Only explicitly provided fields are applied by PATCH."""

    title: str | None = Field(default=None, min_length=1, max_length=180)
    author_id: int | None = Field(default=None, gt=0)
    isbn: str | None = Field(default=None, min_length=10, max_length=17)
    genre: Genre | None = None
    published_year: int | None = Field(default=None, ge=1450, le=2100)
    pages: int | None = Field(default=None, ge=1, le=10000)
    available: bool | None = None

    @field_validator("title")
    @classmethod
    def normalize_title(cls, value: str | None) -> str | None:
        if value is None:
            raise ValueError("Title cannot be null")
        normalized = " ".join(value.split())
        if not normalized:
            raise ValueError("Title must not be blank")
        return normalized

    @field_validator("author_id", "isbn", "genre", "published_year", "pages", "available")
    @classmethod
    def reject_null_values(cls, value: object) -> object:
        if value is None:
            raise ValueError("Use a non-null value for this field")
        return value

    @field_validator("isbn")
    @classmethod
    def validate_isbn(cls, value: str | None) -> str | None:
        return _validate_isbn(value) if value is not None else None


class BookRead(ReadSchema):
    """Public book representation."""

    id: int
    title: str
    author_id: int
    isbn: str
    genre: Genre
    published_year: int
    pages: int
    available: bool


class BookPage(ReadSchema):
    """Typed books pagination response."""

    items: list[BookRead]
    total: int = Field(ge=0)
    page: int = Field(ge=1)
    size: int = Field(ge=1, le=100)


Sort = Annotated[
    BookSort, Field(description="Allowed single-field and stable multi-field sort keys")
]
