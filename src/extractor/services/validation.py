"""File validation checks for the extractor pipeline."""

from __future__ import annotations

import pymupdf

from src.extractor.exceptions import (
    EmptyOrCorruptedError,
    EncryptedFileError,
    UnsupportedFileTypeError,
)
from src.extractor.models.file_info import FileInfo

SUPPORTED_EXTENSIONS: set[str] = {
    # Native PDF
    ".pdf",
    # Native text
    ".txt",
    ".md",
    ".csv",
    ".tsv",
    ".json",
    ".xml",
    ".html",
    # Native image
    ".png",
    ".jpg",
    ".jpeg",
    ".tiff",
    ".bmp",
    ".webp",
    # Office / OpenDocument / RTF
    ".docx",
    ".doc",
    ".xlsx",
    ".xls",
    ".pptx",
    ".ppt",
    ".odt",
    ".ods",
    ".odp",
    ".rtf",
}

_ENCRYPTED_OLE_MARKER = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"


def validate_file(file_info: FileInfo) -> None:
    """Run all validation checks on a single file.

    Raises the appropriate ExtractorError subclass on failure.
    """
    _check_empty(file_info)
    _check_supported_type(file_info)
    _check_encrypted(file_info)


def _check_empty(file_info: FileInfo) -> None:
    if len(file_info.content_bytes) == 0:
        raise EmptyOrCorruptedError(
            f"File '{file_info.filename}' is empty or corrupted."
        )


def _check_supported_type(file_info: FileInfo) -> None:
    if file_info.extension not in SUPPORTED_EXTENSIONS:
        raise UnsupportedFileTypeError(
            f"File type '{file_info.extension}' is not supported.",
            details={"extension": file_info.extension},
        )


def _check_encrypted(file_info: FileInfo) -> None:
    if file_info.extension == ".pdf":
        _check_pdf_encrypted(file_info)
    elif file_info.extension in {
        ".docx",
        ".doc",
        ".xlsx",
        ".xls",
        ".pptx",
        ".ppt",
        ".odt",
        ".ods",
        ".odp",
        ".rtf",
    }:
        _check_office_encrypted(file_info)


def _check_pdf_encrypted(file_info: FileInfo) -> None:
    try:
        doc = pymupdf.open(stream=file_info.content_bytes, filetype="pdf")
        if doc.is_encrypted:
            raise EncryptedFileError(
                f"File '{file_info.filename}' is encrypted. "
                "Please unlock or export to an unprotected PDF."
            )
        doc.close()
    except EncryptedFileError:
        raise
    except Exception:
        raise EmptyOrCorruptedError(
            f"File '{file_info.filename}' could not be read as a valid PDF."
        ) from None


def _check_office_encrypted(file_info: FileInfo) -> None:
    data = file_info.content_bytes
    if data[:8] == _ENCRYPTED_OLE_MARKER:
        if b"EncryptedPackage" in data[:4096]:
            raise EncryptedFileError(
                f"File '{file_info.filename}' appears to be encrypted. "
                "Please unlock or export to PDF."
            )
