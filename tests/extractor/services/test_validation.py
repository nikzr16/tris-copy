"""Tests for the validation service."""

from __future__ import annotations

import pytest
from src.extractor.exceptions import (
    EmptyOrCorruptedError,
    EncryptedFileError,
    UnsupportedFileTypeError,
)
from src.extractor.models.file_info import FileInfo
from src.extractor.services.validation import validate_file


def _file_info(
    content: bytes,
    filename: str = "test.pdf",
    extension: str = ".pdf",
    media_type: str = "application/pdf",
) -> FileInfo:
    return FileInfo(
        document_id="test-id",
        filename=filename,
        media_type=media_type,
        extension=extension,
        content_bytes=content,
    )


def test_valid_pdf_passes(valid_pdf_bytes: bytes) -> None:
    info = _file_info(valid_pdf_bytes)
    validate_file(info)


def test_valid_text_passes() -> None:
    info = _file_info(b"hello world", "notes.txt", ".txt", "text/plain")
    validate_file(info)


def test_valid_image_passes() -> None:
    png_header = b"\x89PNG\r\n\x1a\n" + b"\x00" * 100
    info = _file_info(png_header, "photo.png", ".png", "image/png")
    validate_file(info)


def test_empty_file_raises_empty_or_corrupted() -> None:
    info = _file_info(b"", "empty.pdf", ".pdf")
    with pytest.raises(EmptyOrCorruptedError):
        validate_file(info)


def test_unsupported_extension_raises_unsupported() -> None:
    info = _file_info(b"data", "file.xyz", ".xyz", "application/octet-stream")
    with pytest.raises(UnsupportedFileTypeError):
        validate_file(info)


def test_encrypted_pdf_raises_encrypted(encrypted_pdf_bytes: bytes) -> None:
    info = _file_info(encrypted_pdf_bytes, "secret.pdf", ".pdf")
    with pytest.raises(EncryptedFileError):
        validate_file(info)


def test_corrupted_pdf_raises_empty_or_corrupted() -> None:
    info = _file_info(b"not-a-pdf", "bad.pdf", ".pdf")
    with pytest.raises(EmptyOrCorruptedError):
        validate_file(info)


def test_supported_office_extension_passes() -> None:
    info = _file_info(
        b"PK\x03\x04" + b"\x00" * 100,
        "doc.docx",
        ".docx",
        "application/vnd.openxmlformats-officedocument"
        ".wordprocessingml.document",
    )
    validate_file(info)


def test_all_text_extensions_pass() -> None:
    for ext in [".txt", ".md", ".csv", ".tsv", ".json", ".xml", ".html"]:
        info = _file_info(b"content", f"file{ext}", ext, "text/plain")
        validate_file(info)


def test_all_image_extensions_pass() -> None:
    for ext in [".png", ".jpg", ".jpeg", ".tiff", ".bmp", ".webp"]:
        info = _file_info(b"\x00" * 10, f"img{ext}", ext, "image/png")
        validate_file(info)
