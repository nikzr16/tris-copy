"""Shared pytest fixtures for app and client setup."""

import os

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

# Ensure app import does not fail during test collection.
os.environ.setdefault("GEMINI_API_KEY", "test-gemini-key")

from src.config import Settings, get_settings
from src.main import create_app


@pytest.fixture
def test_settings(monkeypatch: pytest.MonkeyPatch) -> Settings:
    """Provide stable test settings with a dummy API key."""
    monkeypatch.setenv("GEMINI_API_KEY", "test-gemini-key")
    return Settings()


@pytest.fixture
def app(test_settings: Settings):
    """Create an app instance with test settings dependency override."""
    get_settings.cache_clear()

    def _override_settings() -> Settings:
        return test_settings

    application = create_app()
    application.dependency_overrides[get_settings] = _override_settings
    yield application
    application.dependency_overrides.clear()
    get_settings.cache_clear()


@pytest_asyncio.fixture
async def client(app):
    """Provide an async HTTP client for ASGI endpoint tests."""
    transport = ASGITransport(app=app, raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac
