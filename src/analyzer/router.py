"""POST /analyze — TRIS multi-agent analysis endpoint."""

from __future__ import annotations

import json
from typing import Annotated

import anthropic
import openai
from fastapi import APIRouter, Depends, File, Form, UploadFile

from src.analyzer.dependencies import get_claude_client, get_openai_client
from src.analyzer.schemas.config import AnalyzeOptions
from src.analyzer.schemas.response import AnalyzeResponse
from src.analyzer.services.orchestrator import analyze_documents
from src.config import Settings, get_settings
from src.extractor.services.intake import receive_files

router = APIRouter()


@router.post("", response_model=AnalyzeResponse)
async def analyze(
    files: Annotated[list[UploadFile], File(...)],
    options: Annotated[str, Form()] = "{}",
    settings: Annotated[Settings, Depends(get_settings)] = None,  # type: ignore[assignment]
    claude_client: Annotated[anthropic.Anthropic, Depends(get_claude_client)] = None,  # type: ignore[assignment]
    openai_client: Annotated[openai.OpenAI, Depends(get_openai_client)] = None,  # type: ignore[assignment]
) -> AnalyzeResponse:
    """Analyze uploaded tender documents using the multi-agent TRIS pipeline.

    File validation, routing, Office-to-PDF conversion, and text extraction
    are all handled inside the extractor pipeline (called from parse_batch).
    """
    try:
        analyze_options = AnalyzeOptions.model_validate(json.loads(options))
    except Exception:
        analyze_options = AnalyzeOptions()

    request_id, file_infos = await receive_files(files)

    return await analyze_documents(
        request_id=request_id,
        file_infos=file_infos,
        options=analyze_options,
        settings=settings,
        claude_client=claude_client,
        openai_client=openai_client,
    )
