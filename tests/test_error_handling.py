"""Integration tests for standard error envelope handling."""

import pytest
import pytest_asyncio
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from src.common.exceptions import ExternalServiceError, NotFoundError, ValidationError


@pytest.fixture
def app_with_error_routes(app: FastAPI) -> FastAPI:
    @app.get("/errors/validation")
    async def raise_validation_error() -> None:
        raise ValidationError("Validation failed", details={"field": "name"})

    @app.get("/errors/not-found")
    async def raise_not_found_error() -> None:
        raise NotFoundError("Item not found")

    @app.get("/errors/external")
    async def raise_external_service_error() -> None:
        raise ExternalServiceError("Service unavailable")

    @app.get("/errors/unexpected")
    async def raise_unexpected_error() -> None:
        raise RuntimeError("boom")

    return app


@pytest_asyncio.fixture
async def error_client(app_with_error_routes: FastAPI):
    transport = ASGITransport(app=app_with_error_routes, raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac


@pytest.mark.parametrize(
    ("path", "status_code", "error_code", "message", "details"),
    [
        (
            "/errors/validation",
            422,
            "VALIDATION_ERROR",
            "Validation failed",
            {"field": "name"},
        ),
        ("/errors/not-found", 404, "NOT_FOUND", "Item not found", None),
        (
            "/errors/external",
            502,
            "EXTERNAL_SERVICE_ERROR",
            "Service unavailable",
            None,
        ),
    ],
)
async def test_app_errors_return_standard_envelope(
    error_client: AsyncClient,
    path: str,
    status_code: int,
    error_code: str,
    message: str,
    details: object,
) -> None:
    response = await error_client.get(path)

    assert response.status_code == status_code
    assert response.json() == {
        "error": {
            "code": error_code,
            "message": message,
            "details": details,
        }
    }


async def test_unhandled_exception_returns_internal_error(
    error_client: AsyncClient,
) -> None:
    response = await error_client.get("/errors/unexpected")

    assert response.status_code == 500
    assert response.json() == {
        "error": {
            "code": "INTERNAL_ERROR",
            "message": "An unexpected internal error occurred.",
            "details": None,
        }
    }
