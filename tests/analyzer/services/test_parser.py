"""Tests for the document parser service."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

from src.analyzer.services.parser import parse_batch, parse_file
from src.extractor.models.enums import FileCategory, SourceKind
from src.extractor.models.file_info import FileInfo


def _file_info(
    content: bytes,
    filename: str = "test.pdf",
    extension: str = ".pdf",
    media_type: str = "application/pdf",
    source_kind: SourceKind = SourceKind.PDF,
    file_category: FileCategory = FileCategory.NATIVE_PDF,
) -> FileInfo:
    fi = FileInfo(
        document_id="doc-1",
        filename=filename,
        media_type=media_type,
        extension=extension,
        content_bytes=content,
    )
    fi.source_kind = source_kind
    fi.file_category = file_category
    return fi


def _settings() -> MagicMock:
    s = MagicMock()
    s.gemini_model = "gemini-test"
    s.gemini_temperature = 0.0
    s.gemini_request_timeout_seconds = 30.0
    return s


class TestParseFile:
    async def test_plain_text_file(self) -> None:
        fi = _file_info(
            b"Hello world",
            filename="README.md",
            extension=".md",
            media_type="text/markdown",
            source_kind=SourceKind.TEXT,
            file_category=FileCategory.NATIVE_TEXT,
        )
        doc = await parse_file(fi, _settings())
        assert doc.text == "Hello world"
        assert doc.page_count == 1

    async def test_image_falls_back_to_ocr(self) -> None:
        fi = _file_info(
            b"\x89PNG...",
            filename="scan.png",
            extension=".png",
            media_type="image/png",
            source_kind=SourceKind.IMAGE,
            file_category=FileCategory.NATIVE_IMAGE,
        )
        with patch(
            "src.analyzer.services.parser._ocr_with_gemini",
            new=AsyncMock(return_value="OCR extracted text"),
        ):
            doc = await parse_file(fi, _settings())
        assert doc.text == "OCR extracted text"

    async def test_sparse_pdf_triggers_ocr(self) -> None:
        import pymupdf

        empty_doc = pymupdf.open()
        empty_doc.new_page()
        pdf_bytes = empty_doc.tobytes()

        fi = _file_info(pdf_bytes, filename="scanned.pdf")
        with patch(
            "src.analyzer.services.parser._ocr_with_gemini",
            new=AsyncMock(return_value="Scanned page text"),
        ):
            doc = await parse_file(fi, _settings())
        assert "Scanned page text" in doc.text
        assert len(doc.warnings) > 0


class TestParseBatch:
    async def test_single_file_batch(self) -> None:
        fi = _file_info(
            b"Contract terms.",
            filename="contract.txt",
            extension=".txt",
            media_type="text/plain",
            source_kind=SourceKind.TEXT,
            file_category=FileCategory.NATIVE_TEXT,
        )
        ctx = await parse_batch("req-1", [fi], _settings())
        assert ctx.request_id == "req-1"
        assert len(ctx.documents) == 1
        assert "contract.txt" in ctx.combined_text

    async def test_multiple_files_merged(self) -> None:
        fi1 = _file_info(
            b"Doc one.",
            filename="a.txt",
            extension=".txt",
            media_type="text/plain",
            source_kind=SourceKind.TEXT,
            file_category=FileCategory.NATIVE_TEXT,
        )
        fi2 = _file_info(
            b"Doc two.",
            filename="b.txt",
            extension=".txt",
            media_type="text/plain",
            source_kind=SourceKind.TEXT,
            file_category=FileCategory.NATIVE_TEXT,
        )
        fi2.document_id = "doc-2"
        ctx = await parse_batch("req-2", [fi1, fi2], _settings())
        assert len(ctx.documents) == 2
        assert "a.txt" in ctx.combined_text
        assert "b.txt" in ctx.combined_text
