"""Integration tests for the extractor router endpoint."""

from __future__ import annotations

import json
from types import SimpleNamespace
from unittest.mock import MagicMock

import pymupdf
import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from src.config import Settings, get_settings
from src.extractor.dependencies import get_gemini_client
from src.main import create_app


def _mock_gemini_client(response_text: str = "Extracted content") -> MagicMock:
    client = MagicMock()
    client.models.generate_content.return_value = SimpleNamespace(text=response_text)
    return client


@pytest.fixture
def mock_client() -> MagicMock:
    return _mock_gemini_client()


@pytest.fixture
def app(monkeypatch: pytest.MonkeyPatch, mock_client: MagicMock):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    get_settings.cache_clear()
    get_gemini_client.cache_clear()

    application = create_app()
    application.dependency_overrides[get_settings] = lambda: Settings()
    application.dependency_overrides[get_gemini_client] = lambda: mock_client
    yield application
    application.dependency_overrides.clear()
    get_settings.cache_clear()
    get_gemini_client.cache_clear()


@pytest_asyncio.fixture
async def client(app):
    transport = ASGITransport(app=app, raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac


@pytest.fixture
def valid_pdf_bytes() -> bytes:
    doc = pymupdf.open()
    page = doc.new_page(width=100, height=100)
    page.insert_text((10, 50), "Hello")
    data = doc.tobytes()
    doc.close()
    return data


async def test_extract_valid_pdf(client: AsyncClient, valid_pdf_bytes: bytes) -> None:
    response = await client.post(
        "/extract",
        files=[("files", ("test.pdf", valid_pdf_bytes, "application/pdf"))],
        data={"options": "{}"},
    )
    assert response.status_code == 200
    body = response.json()
    assert "request_id" in body
    assert body["document_count"] == 1
    assert body["success_count"] == 1
    assert body["error_count"] == 0
    assert len(body["results"]) == 1
    assert body["results"][0]["status"] == "success"


async def test_extract_multiple_files(
    client: AsyncClient, valid_pdf_bytes: bytes
) -> None:
    response = await client.post(
        "/extract",
        files=[
            ("files", ("a.pdf", valid_pdf_bytes, "application/pdf")),
            ("files", ("b.txt", b"hello", "text/plain")),
        ],
        data={"options": "{}"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["document_count"] == 2
    assert body["success_count"] == 2


async def test_extract_unsupported_file_returns_error_in_results(
    client: AsyncClient,
) -> None:
    response = await client.post(
        "/extract",
        files=[("files", ("bad.xyz", b"data", "application/octet-stream"))],
        data={"options": "{}"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["error_count"] == 1
    assert body["results"][0]["status"] == "error"
    assert body["results"][0]["error_code"] == "unsupported_file_type"


async def test_mixed_valid_and_invalid(
    client: AsyncClient, valid_pdf_bytes: bytes
) -> None:
    response = await client.post(
        "/extract",
        files=[
            ("files", ("good.pdf", valid_pdf_bytes, "application/pdf")),
            ("files", ("empty.pdf", b"", "application/pdf")),
        ],
        data={"options": "{}"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["success_count"] == 1
    assert body["error_count"] == 1


async def test_response_shape(client: AsyncClient, valid_pdf_bytes: bytes) -> None:
    response = await client.post(
        "/extract",
        files=[("files", ("test.pdf", valid_pdf_bytes, "application/pdf"))],
        data={"options": "{}"},
    )
    body = response.json()
    assert "request_id" in body
    assert "document_count" in body
    assert "success_count" in body
    assert "error_count" in body
    assert "results" in body

    result = body["results"][0]
    assert "document_id" in result
    assert "filename" in result
    assert "media_type" in result
    assert "source_kind" in result
    assert "status" in result
    assert "mode" in result
    assert "format" in result


async def test_invalid_options_returns_422(
    client: AsyncClient, valid_pdf_bytes: bytes
) -> None:
    response = await client.post(
        "/extract",
        files=[("files", ("test.pdf", valid_pdf_bytes, "application/pdf"))],
        data={"options": "not-json"},
    )
    assert response.status_code == 422


async def test_extract_with_custom_mode(
    client: AsyncClient, valid_pdf_bytes: bytes
) -> None:
    options = json.dumps({"mode": "summary"})
    response = await client.post(
        "/extract",
        files=[("files", ("test.pdf", valid_pdf_bytes, "application/pdf"))],
        data={"options": options},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["results"][0]["mode"] == "summary"
