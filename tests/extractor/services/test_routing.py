"""Tests for the routing service."""

from __future__ import annotations

import pytest
from src.extractor.models.enums import FileCategory, SourceKind
from src.extractor.models.file_info import FileInfo
from src.extractor.services.routing import route_file


def _file_info(extension: str) -> FileInfo:
    return FileInfo(
        document_id="id",
        filename=f"file{extension}",
        media_type="application/octet-stream",
        extension=extension,
        content_bytes=b"data",
    )


@pytest.mark.parametrize(
    ("ext", "expected_category", "expected_kind"),
    [
        (".pdf", FileCategory.NATIVE_PDF, SourceKind.PDF),
        (".txt", FileCategory.NATIVE_TEXT, SourceKind.TEXT),
        (".md", FileCategory.NATIVE_TEXT, SourceKind.TEXT),
        (".csv", FileCategory.NATIVE_TEXT, SourceKind.TEXT),
        (".tsv", FileCategory.NATIVE_TEXT, SourceKind.TEXT),
        (".json", FileCategory.NATIVE_TEXT, SourceKind.TEXT),
        (".xml", FileCategory.NATIVE_TEXT, SourceKind.TEXT),
        (".html", FileCategory.NATIVE_TEXT, SourceKind.TEXT),
        (".png", FileCategory.NATIVE_IMAGE, SourceKind.IMAGE),
        (".jpg", FileCategory.NATIVE_IMAGE, SourceKind.IMAGE),
        (".jpeg", FileCategory.NATIVE_IMAGE, SourceKind.IMAGE),
        (".tiff", FileCategory.NATIVE_IMAGE, SourceKind.IMAGE),
        (".bmp", FileCategory.NATIVE_IMAGE, SourceKind.IMAGE),
        (".webp", FileCategory.NATIVE_IMAGE, SourceKind.IMAGE),
        (".docx", FileCategory.OFFICE, SourceKind.OFFICE),
        (".doc", FileCategory.OFFICE, SourceKind.OFFICE),
        (".xlsx", FileCategory.OFFICE, SourceKind.OFFICE),
        (".xls", FileCategory.OFFICE, SourceKind.OFFICE),
        (".pptx", FileCategory.OFFICE, SourceKind.OFFICE),
        (".ppt", FileCategory.OFFICE, SourceKind.OFFICE),
        (".odt", FileCategory.OFFICE, SourceKind.OFFICE),
        (".ods", FileCategory.OFFICE, SourceKind.OFFICE),
        (".odp", FileCategory.OFFICE, SourceKind.OFFICE),
        (".rtf", FileCategory.OFFICE, SourceKind.OFFICE),
    ],
)
def test_route_file_sets_correct_category_and_kind(
    ext: str,
    expected_category: FileCategory,
    expected_kind: SourceKind,
) -> None:
    info = _file_info(ext)
    route_file(info)
    assert info.file_category == expected_category
    assert info.source_kind == expected_kind
