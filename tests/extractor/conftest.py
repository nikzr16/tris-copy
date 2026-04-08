"""Shared fixtures for extractor tests."""

from __future__ import annotations

import io
from typing import Any

import pymupdf
import pytest
from fastapi import UploadFile


def make_upload_file(
    content: bytes,
    filename: str = "test.pdf",
    content_type: str = "application/pdf",
) -> UploadFile:
    """Create an UploadFile for testing."""
    return UploadFile(
        file=io.BytesIO(content),
        filename=filename,
        headers={"content-type": content_type},
    )


@pytest.fixture
def valid_pdf_bytes() -> bytes:
    """Minimal valid PDF bytes."""
    doc = pymupdf.open()
    page = doc.new_page(width=100, height=100)
    page.insert_text((10, 50), "Hello")
    data = doc.tobytes()
    doc.close()
    return data


@pytest.fixture
def encrypted_pdf_bytes() -> bytes:
    """Minimal encrypted PDF bytes."""
    doc = pymupdf.open()
    doc.new_page(width=100, height=100)
    perm = pymupdf.PDF_PERM_ACCESSIBILITY
    encrypt_meth = pymupdf.PDF_ENCRYPT_AES_256
    data = doc.tobytes(
        encryption=encrypt_meth,
        owner_pw="owner",
        user_pw="user",
        permissions=perm,
    )
    doc.close()
    return data


@pytest.fixture
def sample_uploads(valid_pdf_bytes: bytes) -> dict[str, Any]:
    """Collection of sample UploadFile objects for common scenarios."""
    return {
        "valid_pdf": make_upload_file(valid_pdf_bytes, "report.pdf", "application/pdf"),
        "empty_file": make_upload_file(b"", "empty.pdf", "application/pdf"),
        "unsupported": make_upload_file(
            b"data", "file.xyz", "application/octet-stream"
        ),
        "text_file": make_upload_file(b"hello world", "notes.txt", "text/plain"),
    }
