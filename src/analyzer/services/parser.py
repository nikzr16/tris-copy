"""Document parser — delegates to the extractor pipeline for text extraction.

All file validation, routing, Office conversion, chunking, and Gemini calls
are handled by the shared extractor pipeline.  The analyzer-specific parse
model (emini-3.1-flash-lite-preview by default) is applied via a settings copy so
the main Gemini model used by sub-agents is not affected.
"""

from __future__ import annotations

import logging

from src.analyzer.exceptions import DocumentParseError
from src.analyzer.models.context import DocumentContext, ParsedDocument
from src.config import Settings
from src.extractor.dependencies import get_gemini_client
from src.extractor.models.enums import SourceKind
from src.extractor.models.file_info import FileInfo
from src.extractor.schemas.options import ExtractMode, ExtractOptions, OutputFormat
from src.extractor.services.extraction import extract_document

logger = logging.getLogger("tris.analyzer.parser")

# Extractor options for the parse stage — full-text, markdown output, no chunking limits
_PARSE_EXTRACT_OPTIONS = ExtractOptions(
    mode=ExtractMode.FULL_TEXT,
    format=OutputFormat.MARKDOWN,
    max_retries=2,
    allow_chunking=True,
)


async def parse_file(file_info: FileInfo, settings: Settings) -> ParsedDocument:
    """Convert a single FileInfo into a ParsedDocument via the extractor pipeline.

    Uses the lite Gemini model configured in ``settings.analyze_parse_gemini_model``.
    Validation, routing, Office-to-PDF conversion, chunking and Gemini calls are
    all handled internally by :func:`extract_document`.
    """
    # Override gemini_model to the fast lite model for this extraction step
    parse_settings = settings.model_copy(
        update={
            "gemini_model": settings.analyze_parse_gemini_model,
            "gemini_request_timeout_seconds": settings.analyze_gemini_timeout_seconds,
        }
    )
    client = get_gemini_client()

    logger.info(
        f"[Parser] Extracting '{file_info.filename}' "
        f"via extractor pipeline (model: {parse_settings.gemini_model})"
    )

    result = await extract_document(
        file_info=file_info,
        options=_PARSE_EXTRACT_OPTIONS,
        settings=parse_settings,
        client=client,
    )

    if result.status == "error":
        raise DocumentParseError(
            f"Extractor failed for '{file_info.filename}': "
            f"[{result.error_code}] {result.error_message}"
        )

    text = result.output_text or ""
    page_count = result.chunk_count  # chunk_count ≈ page groups; minimum 1

    logger.info(
        f"[Parser] '{file_info.filename}' extracted "
        f"({len(text):,} chars, {page_count} chunk(s))"
    )

    # source_kind comes back as a string literal from DocumentResult
    try:
        source_kind = SourceKind(result.source_kind)
    except ValueError:
        source_kind = SourceKind.PDF

    warnings = list(result.warnings)

    return ParsedDocument(
        document_id=file_info.document_id,
        filename=file_info.filename,
        source_kind=source_kind,
        text=text,
        page_count=page_count,
        warnings=warnings,
    )


async def parse_batch(
    request_id: str,
    file_infos: list[FileInfo],
    settings: Settings,
) -> DocumentContext:
    """Parse all files concurrently and merge into a single DocumentContext."""
    import asyncio

    parsed = await asyncio.gather(
        *[parse_file(f, settings) for f in file_infos],
        return_exceptions=True,
    )

    documents: list[ParsedDocument] = []
    errors: list[str] = []

    for result in parsed:
        if isinstance(result, Exception):
            errors.append(str(result))
        elif isinstance(result, ParsedDocument):
            documents.append(result)

    if errors:
        raise DocumentParseError(
            f"Failed to parse {len(errors)} document(s): {'; '.join(errors)}"
        )

    separator = "\n\n---\n\n"
    parts = [f"### Document: {doc.filename}\n\n{doc.text}" for doc in documents]
    combined_text = separator.join(parts)

    return DocumentContext(
        request_id=request_id,
        documents=documents,
        combined_text=combined_text,
        total_characters=len(combined_text),
        total_pages=sum(d.page_count for d in documents),
    )
