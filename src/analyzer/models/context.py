"""Internal data models for parsed document context."""

from __future__ import annotations

from dataclasses import dataclass, field

from src.extractor.models.enums import SourceKind


@dataclass
class ParsedDocument:
    """Plain-text representation of a single uploaded document."""

    document_id: str
    filename: str
    source_kind: SourceKind
    text: str
    page_count: int
    warnings: list[str] = field(default_factory=list)


@dataclass
class DocumentContext:
    """All parsed documents merged into a single analysis context."""

    request_id: str
    documents: list[ParsedDocument]
    combined_text: str
    total_characters: int
    total_pages: int
