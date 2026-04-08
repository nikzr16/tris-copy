"""Tests for the extraction orchestrator."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock

import pymupdf
import pytest
from src.config import Settings
from src.extractor.models.file_info import FileInfo
from src.extractor.schemas.options import ExtractOptions
from src.extractor.services.extraction import extract_batch, extract_document


@pytest.fixture
def settings(monkeypatch: pytest.MonkeyPatch) -> Settings:
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    return Settings()


@pytest.fixture
def valid_pdf_bytes() -> bytes:
    doc = pymupdf.open()
    page = doc.new_page(width=100, height=100)
    page.insert_text((10, 50), "Hello")
    data = doc.tobytes()
    doc.close()
    return data


def _file_info(
    content: bytes,
    filename: str = "test.pdf",
    extension: str = ".pdf",
    media_type: str = "application/pdf",
) -> FileInfo:
    return FileInfo(
        document_id="doc-1",
        filename=filename,
        media_type=media_type,
        extension=extension,
        content_bytes=content,
    )


def _mock_client(response_text: str = "Extracted content") -> MagicMock:
    client = MagicMock()
    client.models.generate_content.return_value = SimpleNamespace(text=response_text)
    return client


async def test_valid_pdf_produces_success(
    valid_pdf_bytes: bytes, settings: Settings
) -> None:
    info = _file_info(valid_pdf_bytes)
    client = _mock_client("# Title\n\nExtracted text")
    options = ExtractOptions()

    result = await extract_document(info, options, settings, client)

    assert result.status == "success"
    assert result.source_kind == "pdf"
    assert result.output_text is not None


async def test_encrypted_pdf_produces_error(settings: Settings) -> None:
    doc = pymupdf.open()
    doc.new_page(width=100, height=100)
    encrypted = doc.tobytes(
        encryption=pymupdf.PDF_ENCRYPT_AES_256,
        owner_pw="owner",
        user_pw="user",
        permissions=pymupdf.PDF_PERM_ACCESSIBILITY,
    )
    doc.close()

    info = _file_info(encrypted, "secret.pdf")
    client = _mock_client()
    options = ExtractOptions()

    result = await extract_document(info, options, settings, client)

    assert result.status == "error"
    assert result.error_code == "action_required_unlock_or_export_pdf"


async def test_empty_file_produces_error(settings: Settings) -> None:
    info = _file_info(b"", "empty.pdf")
    client = _mock_client()
    options = ExtractOptions()

    result = await extract_document(info, options, settings, client)

    assert result.status == "error"
    assert result.error_code == "empty_or_corrupted"


async def test_unsupported_type_produces_error(settings: Settings) -> None:
    info = _file_info(b"data", "file.xyz", ".xyz", "application/octet-stream")
    client = _mock_client()
    options = ExtractOptions()

    result = await extract_document(info, options, settings, client)

    assert result.status == "error"
    assert result.error_code == "unsupported_file_type"


async def test_text_file_produces_success(settings: Settings) -> None:
    info = _file_info(b"Hello world", "notes.txt", ".txt", "text/plain")
    client = _mock_client("This is the extracted text content.")
    options = ExtractOptions()

    result = await extract_document(info, options, settings, client)

    assert result.status == "success"
    assert result.source_kind == "text"


async def test_batch_mixed_results(
    valid_pdf_bytes: bytes, settings: Settings
) -> None:
    valid = _file_info(valid_pdf_bytes, "good.pdf")
    valid.document_id = "doc-good"
    invalid = _file_info(b"", "empty.pdf")
    invalid.document_id = "doc-bad"

    client = _mock_client("Extracted content")
    options = ExtractOptions()

    success_count, error_count, results = await extract_batch(
        [valid, invalid], options, settings, client
    )

    assert success_count == 1
    assert error_count == 1
    assert len(results) == 2
    assert results[0].status == "success"
    assert results[1].status == "error"
