"""Author API contracts."""

from pydantic import Field, field_validator

from app.schemas.common import ReadSchema


class AuthorCreate(ReadSchema):
    """Fields required to create an author."""

    name: str = Field(min_length=2, max_length=120, examples=["Robert C. Martin"])
    biography: str = Field(default="", max_length=2000, examples=["Software engineer and author."])
    birth_year: int | None = Field(default=None, ge=1000, le=2100, examples=[1952])
    nationality: str | None = Field(
        default=None, min_length=2, max_length=80, examples=["American"]
    )

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        normalized = " ".join(value.split())
        if len(normalized) < 2:
            raise ValueError("Author name must contain at least two non-space characters")
        return normalized

    @field_validator("biography")
    @classmethod
    def normalize_biography(cls, value: str) -> str:
        return value.strip()


class AuthorUpdate(ReadSchema):
    """Fields accepted for partial author updates."""

    name: str | None = Field(default=None, min_length=2, max_length=120)
    biography: str | None = Field(default=None, max_length=2000)
    birth_year: int | None = Field(default=None, ge=1000, le=2100)
    nationality: str | None = Field(default=None, min_length=2, max_length=80)

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str | None) -> str | None:
        if value is None:
            raise ValueError("Name cannot be null")
        normalized = " ".join(value.split())
        if len(normalized) < 2:
            raise ValueError("Author name must contain at least two non-space characters")
        return normalized

    @field_validator("biography", "birth_year", "nationality")
    @classmethod
    def reject_null_values(cls, value: object) -> object:
        if value is None:
            raise ValueError("Use a non-null value for this field")
        return value


class AuthorRead(ReadSchema):
    """Public author representation."""

    id: int
    name: str
    biography: str
    birth_year: int | None
    nationality: str | None


class AuthorPage(ReadSchema):
    """Typed author pagination response."""

    items: list[AuthorRead]
    total: int = Field(ge=0)
    page: int = Field(ge=1)
    size: int = Field(ge=1, le=100)
