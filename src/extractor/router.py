"""Extractor API endpoint."""

import json
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, UploadFile
from google import genai
from pydantic import ValidationError

from src.common.exceptions import ValidationError as AppValidationError
from src.config import Settings, get_settings
from src.extractor.dependencies import get_gemini_client
from src.extractor.schemas.options import ExtractOptions
from src.extractor.schemas.response import ExtractResponse
from src.extractor.services.extraction import extract_batch
from src.extractor.services.intake import receive_files

router = APIRouter()


@router.post("", response_model=ExtractResponse)
async def extract(
    files: Annotated[list[UploadFile], File(...)],
    options: Annotated[str, Form()] = "{}",
    settings: Annotated[Settings, Depends(get_settings)] = None,  # type: ignore[assignment]
    client: Annotated[genai.Client, Depends(get_gemini_client)] = None,  # type: ignore[assignment]
) -> ExtractResponse:
    """Accept uploaded files for document extraction."""
    try:
        options_data = json.loads(options)
        extract_options = ExtractOptions.model_validate(options_data)
    except (json.JSONDecodeError, ValidationError) as exc:
        raise AppValidationError(
            "Invalid extraction options.", details=str(exc)
        ) from exc

    request_id, file_infos = await receive_files(files)

    success_count, error_count, results = await extract_batch(
        file_infos, extract_options, settings, client
    )

    return ExtractResponse(
        request_id=request_id,
        document_count=len(file_infos),
        success_count=success_count,
        error_count=error_count,
        results=results,
    )
