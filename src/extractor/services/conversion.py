"""LibreOffice headless PDF conversion for Office, OpenDocument, and RTF files."""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

from src.config import Settings
from src.extractor.exceptions import ManualFallbackUnavailableError
from src.extractor.models.enums import SourceKind
from src.extractor.models.file_info import FileInfo
from src.extractor.models.normalized import NormalizedInput

_CONVERSION_TIMEOUT_SECONDS = 30


def convert_to_pdf(file_info: FileInfo, settings: Settings) -> NormalizedInput:
    """Convert an Office/OpenDocument/RTF file to PDF via LibreOffice headless.

    Returns a NormalizedInput with source_kind=pdf on success.
    Raises ManualFallbackUnavailableError when conversion fails for any reason.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        input_path = Path(tmpdir) / file_info.filename
        input_path.write_bytes(file_info.content_bytes)

        try:
            subprocess.run(
                [
                    settings.libreoffice_path,
                    "--headless",
                    "--convert-to",
                    "pdf",
                    "--outdir",
                    tmpdir,
                    str(input_path),
                ],
                check=True,
                capture_output=True,
                timeout=_CONVERSION_TIMEOUT_SECONDS,
            )
        except FileNotFoundError:
            raise ManualFallbackUnavailableError(
                f"LibreOffice is not available to convert '{file_info.filename}'. "
                "Please export the file to PDF manually and re-upload."
            ) from None
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
            raise ManualFallbackUnavailableError(
                f"Automated PDF conversion failed for '{file_info.filename}'. "
                "Please export the file to PDF manually and re-upload."
            ) from exc

        stem = input_path.stem
        output_path = Path(tmpdir) / f"{stem}.pdf"
        if not output_path.exists():
            raise ManualFallbackUnavailableError(
                f"LibreOffice did not produce a PDF for '{file_info.filename}'. "
                "Please export the file to PDF manually and re-upload."
            )

        pdf_bytes = output_path.read_bytes()

    return NormalizedInput(
        content=pdf_bytes,
        source_kind=SourceKind.PDF,
        media_type="application/pdf",
        original_filename=file_info.filename,
    )
