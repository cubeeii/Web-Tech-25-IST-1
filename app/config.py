"""Typed environment-backed application settings."""

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration; secrets and database URLs stay outside source control."""

    title: str = "BookNest API"
    version: str = "1.0.0"
    api_prefix: str = "/api/v1"
    database_url: str = Field(
        default="postgresql+psycopg://localhost:5432/booknest",
        validation_alias="DATABASE_URL",
    )
    sql_echo: bool = Field(default=False, validation_alias="SQL_ECHO")

    model_config = SettingsConfigDict(extra="ignore")


settings = Settings()
