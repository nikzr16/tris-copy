"""Request schemas for the document extractor endpoint."""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class ExtractMode(StrEnum):
    FULL_TEXT = "full-text"
    SUMMARY = "summary"
    STRUCTURED = "structured"
    METADATA = "metadata"
    TABLE = "table"


class OutputFormat(StrEnum):
    JSON = "json"
    MARKDOWN = "markdown"
    TEXT = "text"


class ChunkUnit(StrEnum):
    AUTO = "auto"
    PAGE = "page"
    SECTION = "section"
    CHARACTER = "character"


class ChunkMergeStrategy(StrEnum):
    CONCAT_TEXT = "concat_text"
    CONCAT_MARKDOWN = "concat_markdown"
    JSON_OBJECT = "json_object"
    JSON_ARRAY = "json_array"


class ChunkingPolicy(BaseModel):
    enabled: bool = True
    unit: ChunkUnit = ChunkUnit.AUTO
    target_size: int = Field(default=10, ge=1)
    overlap: int = Field(default=1, ge=0)
    max_chunks: int = Field(default=20, ge=1, le=100)
    merge_strategy: ChunkMergeStrategy = ChunkMergeStrategy.CONCAT_MARKDOWN


class ExtractOptions(BaseModel):
    mode: ExtractMode = ExtractMode.FULL_TEXT
    format: OutputFormat = OutputFormat.MARKDOWN
    schema_: dict[str, Any] | None = Field(default=None, alias="schema")
    max_retries: int = Field(default=2, ge=0, le=5)
    allow_chunking: bool = True
    chunking: ChunkingPolicy = Field(default_factory=ChunkingPolicy)

    model_config = {"populate_by_name": True}
