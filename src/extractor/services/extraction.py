"""Per-document orchestration across all pipeline stages."""

from __future__ import annotations

import asyncio
import json
from typing import Awaitable, Callable, TypeVar

from google import genai

from src.config import Settings
from src.extractor.exceptions import ExtractorError
from src.extractor.models.enums import FileCategory
from src.extractor.models.file_info import FileInfo
from src.extractor.models.normalized import NormalizedInput
from src.extractor.schemas.options import ExtractOptions
from src.extractor.schemas.response import DocumentResult
from src.extractor.services.chunking import complexity_guard, merge_chunks
from src.extractor.services.conversion import convert_to_pdf
from src.extractor.services.gemini import call_gemini
from src.extractor.services.output import process_output, validate_mode_applicability
from src.extractor.services.preparation import prepare_native
from src.extractor.services.routing import route_file
from src.extractor.services.validation import validate_file

T = TypeVar("T")
R = TypeVar("R")


async def _run_with_concurrency(
    items: list[T],
    limit: int,
    worker: Callable[[T], Awaitable[R]],
) -> list[R]:
    """Run async worker over items while preserving input order."""
    concurrency_limit = max(limit, 1)
    if len(items) <= 1 or concurrency_limit == 1:
        return [await worker(item) for item in items]

    semaphore = asyncio.Semaphore(concurrency_limit)

    async def _bounded(item: T) -> R:
        async with semaphore:
            return await worker(item)

    tasks = [asyncio.create_task(_bounded(item)) for item in items]
    return list(await asyncio.gather(*tasks))


async def extract_document(
    file_info: FileInfo,
    options: ExtractOptions,
    settings: Settings,
    client: genai.Client,
) -> DocumentResult:
    """Orchestrate the full extraction pipeline for a single document."""
    try:
        validate_file(file_info)
        route_file(file_info)

        is_converted_office = file_info.file_category == FileCategory.OFFICE

        if is_converted_office:
            normalized = convert_to_pdf(file_info, settings)
        else:
            normalized = prepare_native(file_info)

        validate_mode_applicability(options.mode, file_info.source_kind, options)

        chunks = complexity_guard(normalized, options, settings)

        async def _extract_chunk(chunk: NormalizedInput) -> str:
            return await call_gemini(
                chunk,
                options,
                settings,
                client,
                is_converted_office=is_converted_office,
            )

        chunk_outputs = await _run_with_concurrency(
            chunks,
            settings.extract_chunk_concurrency,
            _extract_chunk,
        )

        if len(chunk_outputs) > 1:
            merged = merge_chunks(chunk_outputs, options.chunking)
            raw_output = (
                merged if isinstance(merged, str) else json.dumps(merged)
            )
        else:
            raw_output = chunk_outputs[0]

        output_text, output_json = process_output(
            raw_output, options.mode, options.format, options
        )

        return DocumentResult(
            document_id=file_info.document_id,
            filename=file_info.filename,
            media_type=file_info.media_type,
            source_kind=file_info.source_kind.value,
            status="success",
            mode=options.mode,
            format=options.format,
            output_text=output_text,
            output_json=output_json,
            chunk_count=len(chunks),
        )

    except ExtractorError as exc:
        return DocumentResult(
            document_id=file_info.document_id,
            filename=file_info.filename,
            media_type=file_info.media_type,
            source_kind=file_info.source_kind.value,
            status="error",
            mode=options.mode,
            format=options.format,
            error_code=exc.error_code,
            error_message=exc.message,
        )


async def extract_batch(
    file_infos: list[FileInfo],
    options: ExtractOptions,
    settings: Settings,
    client: genai.Client,
) -> tuple[int, int, list[DocumentResult]]:
    """Process each file independently and collect results.

    Returns (success_count, error_count, results).
    """
    async def _extract_for_file(file_info: FileInfo) -> DocumentResult:
        return await extract_document(file_info, options, settings, client)

    results = await _run_with_concurrency(
        file_infos,
        settings.extract_batch_concurrency,
        _extract_for_file,
    )
    success_count = sum(1 for result in results if result.status == "success")
    error_count = len(results) - success_count
    return success_count, error_count, results
