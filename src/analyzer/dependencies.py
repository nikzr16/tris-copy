"""Module-scoped dependency factories for the analyzer."""

from __future__ import annotations

from functools import lru_cache

import anthropic
import openai

from src.config import get_settings


@lru_cache(maxsize=1)
def get_claude_client() -> anthropic.Anthropic:
    """Return a cached Anthropic client configured from application settings."""
    settings = get_settings()
    return anthropic.Anthropic(api_key=settings.anthropic_api_key)


@lru_cache(maxsize=1)
def get_openai_client() -> openai.OpenAI:
    """Return a cached OpenAI client configured from application settings."""
    settings = get_settings()
    return openai.OpenAI(api_key=settings.openai_api_key)
