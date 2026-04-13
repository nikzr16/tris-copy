"""Pydantic schemas for analyzer API request options."""

from __future__ import annotations

from pydantic import BaseModel, Field


class AnalyzeOptions(BaseModel):
    """User-facing options for a TRIS analysis request."""

    system_prompt_override: str | None = None
    max_review_iterations: int | None = Field(default=None, ge=1, le=10)
    output_format: str = "markdown"
