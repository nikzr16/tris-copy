"""Tests for the intake service."""

from __future__ import annotations

import pytest
from fastapi import UploadFile
from src.extractor.services.intake import receive_files

from tests.extractor.conftest import make_upload_file


@pytest.fixture
def uploads() -> list[UploadFile]:
    return [
        make_upload_file(b"pdf-content", "report.pdf", "application/pdf"),
        make_upload_file(b"text-content", "notes.txt", "text/plain"),
    ]


async def test_receive_files_returns_request_id_and_file_infos(
    uploads: list[UploadFile],
) -> None:
    request_id, file_infos = await receive_files(uploads)

    assert isinstance(request_id, str)
    assert len(request_id) == 36  # UUID format
    assert len(file_infos) == 2


async def test_each_file_gets_unique_document_id(
    uploads: list[UploadFile],
) -> None:
    _, file_infos = await receive_files(uploads)

    ids = [fi.document_id for fi in file_infos]
    assert len(set(ids)) == 2


async def test_file_info_captures_metadata(
    uploads: list[UploadFile],
) -> None:
    _, file_infos = await receive_files(uploads)

    pdf_info = file_infos[0]
    assert pdf_info.filename == "report.pdf"
    assert pdf_info.extension == ".pdf"
    assert pdf_info.media_type == "application/pdf"
    assert pdf_info.content_bytes == b"pdf-content"

    txt_info = file_infos[1]
    assert txt_info.filename == "notes.txt"
    assert txt_info.extension == ".txt"
    assert txt_info.media_type == "text/plain"


async def test_receive_single_file() -> None:
    upload = make_upload_file(b"single", "one.md", "text/markdown")
    request_id, file_infos = await receive_files([upload])

    assert len(file_infos) == 1
    assert file_infos[0].filename == "one.md"
    assert file_infos[0].extension == ".md"
