"""Response schemas for the document extractor endpoint."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

from src.extractor.schemas.options import ExtractMode, OutputFormat


class DocumentResult(BaseModel):
    document_id: str
    filename: str
    media_type: str
    source_kind: Literal["pdf", "text", "image", "office"]
    status: Literal["success", "error"]
    mode: ExtractMode
    format: OutputFormat
    output_text: str | None = None
    output_json: dict[str, Any] | list[Any] | None = None
    warnings: list[str] = Field(default_factory=list)
    chunk_count: int = Field(default=1, ge=1)
    error_code: str | None = None
    error_message: str | None = None


class ExtractResponse(BaseModel):
    request_id: str
    document_count: int = Field(ge=1)
    success_count: int = Field(ge=0)
    error_count: int = Field(ge=0)
    results: list[DocumentResult]
