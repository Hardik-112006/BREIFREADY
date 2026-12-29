"""Tests for environment-driven settings."""

import pytest
from sqlalchemy import create_engine

from app.core.config import Settings


@pytest.mark.parametrize("scheme", ["postgres", "postgresql"])
def test_plain_postgres_urls_use_an_installed_driver(scheme):
    settings = Settings(DATABASE_URL=f"{scheme}://u:p@host/db?sslmode=require")
    assert settings.DATABASE_URL.startswith("postgresql+psycopg")
    assert settings.DATABASE_URL.endswith("://u:p@host/db?sslmode=require")
    create_engine(settings.DATABASE_URL)  # raises if the driver cannot be imported


@pytest.mark.parametrize("url", ["sqlite:///./x.db", "postgresql+psycopg2://u:p@host/db"])
def test_explicit_database_urls_are_unchanged(url):
    assert Settings(DATABASE_URL=url).DATABASE_URL == url
