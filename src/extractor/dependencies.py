"""Module-scoped dependency helpers for the extractor."""

from __future__ import annotations

from functools import lru_cache

from google import genai

from src.config import Settings, get_settings

__all__ = ["get_settings", "Settings", "get_gemini_client"]


@lru_cache(maxsize=1)
def get_gemini_client() -> genai.Client:
    """Return a cached Gemini client configured from application settings."""
    settings = get_settings()
    return genai.Client(api_key=settings.gemini_api_key)
