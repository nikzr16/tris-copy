"""Tests for the native input preparation service."""

from __future__ import annotations

import pytest
from src.extractor.models.enums import FileCategory, SourceKind
from src.extractor.models.file_info import FileInfo
from src.extractor.services.preparation import prepare_native


def _file_info(
    category: FileCategory,
    content: bytes = b"data",
    filename: str = "test",
    media_type: str = "application/octet-stream",
) -> FileInfo:
    return FileInfo(
        document_id="id",
        filename=filename,
        media_type=media_type,
        extension=".pdf",
        content_bytes=content,
        file_category=category,
    )


@pytest.mark.parametrize(
    ("category", "expected_kind"),
    [
        (FileCategory.NATIVE_PDF, SourceKind.PDF),
        (FileCategory.NATIVE_TEXT, SourceKind.TEXT),
        (FileCategory.NATIVE_IMAGE, SourceKind.IMAGE),
    ],
)
def test_prepare_native_returns_correct_source_kind(
    category: FileCategory,
    expected_kind: SourceKind,
) -> None:
    info = _file_info(category)
    result = prepare_native(info)
    assert result.source_kind == expected_kind


def test_prepare_native_preserves_content() -> None:
    content = b"hello pdf"
    info = _file_info(FileCategory.NATIVE_PDF, content=content)
    result = prepare_native(info)
    assert result.content == content


def test_prepare_native_preserves_metadata() -> None:
    info = _file_info(
        FileCategory.NATIVE_TEXT,
        filename="notes.txt",
        media_type="text/plain",
    )
    result = prepare_native(info)
    assert result.original_filename == "notes.txt"
    assert result.media_type == "text/plain"
