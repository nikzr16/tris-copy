"""Internal metadata model for a received file."""

from __future__ import annotations

from dataclasses import dataclass, field

from src.extractor.models.enums import FileCategory, SourceKind


@dataclass
class FileInfo:
    document_id: str
    filename: str
    media_type: str
    extension: str
    content_bytes: bytes
    file_category: FileCategory = field(default=FileCategory.NATIVE_PDF)
    source_kind: SourceKind = field(default=SourceKind.PDF)
