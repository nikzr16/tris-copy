"""Tests for the Office-to-PDF conversion service."""

from __future__ import annotations

import subprocess
from pathlib import Path
from unittest.mock import patch

import pytest
from src.config import Settings
from src.extractor.exceptions import ManualFallbackUnavailableError
from src.extractor.models.enums import SourceKind
from src.extractor.models.file_info import FileInfo
from src.extractor.services.conversion import convert_to_pdf


def _file_info(filename: str = "doc.docx") -> FileInfo:
    return FileInfo(
        document_id="id",
        filename=filename,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        extension=".docx",
        content_bytes=b"PK\x03\x04fake-zip-content",
    )


@pytest.fixture
def settings(monkeypatch: pytest.MonkeyPatch) -> Settings:
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    return Settings()


def test_successful_conversion(settings: Settings, tmp_path: Path) -> None:
    """Mock a successful LibreOffice run that produces a PDF."""
    info = _file_info()

    def fake_run(
        cmd: list[str], **kwargs: object
    ) -> subprocess.CompletedProcess[bytes]:
        outdir = cmd[5]
        stem = Path(cmd[6]).stem
        pdf_path = Path(outdir) / f"{stem}.pdf"
        pdf_path.write_bytes(b"%PDF-1.4 fake pdf content")
        return subprocess.CompletedProcess(cmd, 0)

    with patch(
        "src.extractor.services.conversion.subprocess.run",
        side_effect=fake_run,
    ):
        result = convert_to_pdf(info, settings)

    assert result.source_kind == SourceKind.PDF
    assert result.media_type == "application/pdf"
    assert result.content == b"%PDF-1.4 fake pdf content"
    assert result.original_filename == "doc.docx"


def test_libreoffice_not_found_raises_fallback(settings: Settings) -> None:
    """FileNotFoundError from missing binary triggers ManualFallbackUnavailableError."""
    info = _file_info()

    with patch(
        "src.extractor.services.conversion.subprocess.run",
        side_effect=FileNotFoundError("libreoffice not found"),
    ):
        with pytest.raises(ManualFallbackUnavailableError, match="not available"):
            convert_to_pdf(info, settings)


def test_nonzero_exit_raises_fallback(settings: Settings) -> None:
    """Non-zero exit code from LibreOffice triggers ManualFallbackUnavailableError."""
    info = _file_info()

    with patch(
        "src.extractor.services.conversion.subprocess.run",
        side_effect=subprocess.CalledProcessError(1, "libreoffice"),
    ):
        with pytest.raises(ManualFallbackUnavailableError, match="conversion failed"):
            convert_to_pdf(info, settings)


def test_timeout_raises_fallback(settings: Settings) -> None:
    """Subprocess timeout triggers ManualFallbackUnavailableError."""
    info = _file_info()

    with patch(
        "src.extractor.services.conversion.subprocess.run",
        side_effect=subprocess.TimeoutExpired("libreoffice", 30),
    ):
        with pytest.raises(ManualFallbackUnavailableError, match="conversion failed"):
            convert_to_pdf(info, settings)


def test_missing_output_pdf_raises_fallback(settings: Settings) -> None:
    """When LibreOffice succeeds but produces no PDF, raise error."""
    info = _file_info()

    def fake_run(
        cmd: list[str], **kwargs: object
    ) -> subprocess.CompletedProcess[bytes]:
        return subprocess.CompletedProcess(cmd, 0)

    with patch(
        "src.extractor.services.conversion.subprocess.run",
        side_effect=fake_run,
    ):
        with pytest.raises(ManualFallbackUnavailableError, match="did not produce"):
            convert_to_pdf(info, settings)
