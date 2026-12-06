"""Application configuration."""

import os
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Settings:
    """Small environment-backed settings object without extra dependencies."""

    title: str = os.getenv("BOOKNEST_TITLE", "BookNest API")
    version: str = os.getenv("BOOKNEST_VERSION", "1.0.0")
    api_prefix: str = "/api/v1"


settings = Settings()
