"""Document parser — converts validated files to plain text."""

from __future__ import annotations

import asyncio

import pymupdf

from src.analyzer.exceptions import DocumentParseError
from src.analyzer.models.context import DocumentContext, ParsedDocument
from src.config import Settings
from src.extractor.dependencies import get_gemini_client
from src.extractor.models.enums import SourceKind
from src.extractor.models.file_info import FileInfo

_OCR_PROMPT = (
    "Extract all text from this image exactly as it appears. "
    "Preserve layout, headings, and table structure where possible. "
    "Return only the extracted text with no commentary."
)

_SPARSE_TEXT_THRESHOLD = 100


def _extract_pdf_text(file_info: FileInfo) -> tuple[str, int]:
    """Extract plain text from a PDF using pymupdf.

    Returns (text, page_count). Falls back to empty string on unreadable pages.
    """
    try:
        doc = pymupdf.open(stream=file_info.content_bytes, filetype="pdf")
        pages: list[str] = []
        for page in doc:
            text = page.get_text()
            if isinstance(text, str):
                pages.append(text)
        return "\n\n".join(pages), len(pages)
    except Exception as exc:
        raise DocumentParseError(
            f"Failed to extract text from PDF '{file_info.filename}': {exc}"
        ) from exc


def _is_sparse(text: str) -> bool:
    """Return True if extracted text is too short to be useful (likely scanned)."""
    return len(text.strip()) < _SPARSE_TEXT_THRESHOLD


async def _ocr_with_gemini(file_info: FileInfo, settings: Settings) -> str:
    """Send an image or scanned PDF to Gemini for OCR text extraction."""
    client = get_gemini_client()
    try:
        import google.genai.types as genai_types

        contents = [
            genai_types.Part.from_bytes(
                data=file_info.content_bytes,
                mime_type=file_info.media_type,
            ),
            _OCR_PROMPT,
        ]
        response = await asyncio.wait_for(
            asyncio.to_thread(
                client.models.generate_content,
                model=settings.gemini_model,
                contents=contents,
            ),
            timeout=settings.gemini_request_timeout_seconds,
        )
        return response.text or ""
    except Exception as exc:
        raise DocumentParseError(
            f"OCR failed for '{file_info.filename}': {exc}"
        ) from exc


async def parse_file(file_info: FileInfo, settings: Settings) -> ParsedDocument:
    """Convert a single validated FileInfo into a ParsedDocument with plain text."""
    warnings: list[str] = []

    if file_info.source_kind in (SourceKind.PDF,):
        text, page_count = _extract_pdf_text(file_info)
        if _is_sparse(text):
            warnings.append(
                f"PDF '{file_info.filename}' appears scanned — falling back to OCR."
            )
            text = await _ocr_with_gemini(file_info, settings)
    elif file_info.source_kind == SourceKind.IMAGE:
        text = await _ocr_with_gemini(file_info, settings)
        page_count = 1
    else:
        # Native text: .txt, .md, .csv, etc.
        try:
            text = file_info.content_bytes.decode("utf-8", errors="replace")
        except Exception as exc:
            raise DocumentParseError(
                f"Failed to decode text file '{file_info.filename}': {exc}"
            ) from exc
        page_count = 1

    return ParsedDocument(
        document_id=file_info.document_id,
        filename=file_info.filename,
        source_kind=file_info.source_kind,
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
