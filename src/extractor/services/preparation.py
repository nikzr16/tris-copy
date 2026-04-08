"""Prepare native inputs into their canonical form for Gemini."""

from __future__ import annotations

from src.extractor.models.enums import FileCategory, SourceKind
from src.extractor.models.file_info import FileInfo
from src.extractor.models.normalized import NormalizedInput

_CATEGORY_TO_SOURCE_KIND: dict[FileCategory, SourceKind] = {
    FileCategory.NATIVE_PDF: SourceKind.PDF,
    FileCategory.NATIVE_TEXT: SourceKind.TEXT,
    FileCategory.NATIVE_IMAGE: SourceKind.IMAGE,
}


def prepare_native(file_info: FileInfo) -> NormalizedInput:
    """Wrap a native file's bytes into a NormalizedInput.

    Only call for native-pdf, native-text, or native-image categories.
    """
    source_kind = _CATEGORY_TO_SOURCE_KIND[file_info.file_category]
    return NormalizedInput(
        content=file_info.content_bytes,
        source_kind=source_kind,
        media_type=file_info.media_type,
        original_filename=file_info.filename,
    )
