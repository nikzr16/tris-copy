"""FastAPI application factory."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi

# Configure TRIS logging to print to console
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(name)s | %(levelname)s | %(message)s",
    datefmt="%H:%M:%S",
)
# Silence noisy third-party loggers
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)

from src.analyzer.router import router as analyzer_router
from src.common.error_handlers import register_error_handlers
from src.config import get_settings
from src.extractor.router import router as extractor_router


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """App lifecycle hook reserved for startup and shutdown tasks."""
    yield


def _patch_upload_fields(node: Any) -> None:
    """Swap OpenAPI 3.1 contentMediaType for 3.0-style format:binary.

    Swagger UI doesn't render a file picker for the 3.1 representation.
    """
    if isinstance(node, dict):
        if node.get("contentMediaType") == "application/octet-stream":
            del node["contentMediaType"]
            node["format"] = "binary"
        for v in node.values():
            _patch_upload_fields(v)
    elif isinstance(node, list):
        for item in node:
            _patch_upload_fields(item)


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    settings = get_settings()

    app = FastAPI(title=settings.app_name, debug=settings.debug, lifespan=lifespan)
    register_error_handlers(app)
    app.include_router(extractor_router, prefix="/extract", tags=["extractor"])
    app.include_router(analyzer_router, prefix="/analyze", tags=["analyzer"])

    @app.get("/health")
    async def health_check() -> dict[str, str]:
        return {"status": "ok", "app": settings.app_name}

    def custom_openapi() -> dict[str, Any]:
        if app.openapi_schema:
            return app.openapi_schema
        schema = get_openapi(
            title=app.title,
            version=app.version,
            routes=app.routes,
        )
        _patch_upload_fields(schema)
        app.openapi_schema = schema
        return schema

    app.openapi = custom_openapi  # type: ignore[method-assign]

    return app


app = create_app()
