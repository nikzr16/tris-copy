"""Size/complexity guard and chunking pipeline."""

from __future__ import annotations

import json
import math
import re
from typing import Any

import pymupdf

from src.config import Settings
from src.extractor.exceptions import SizeOrComplexityLimitError
from src.extractor.models.enums import SourceKind
from src.extractor.models.normalized import NormalizedInput
from src.extractor.schemas.options import (
    ChunkingPolicy,
    ChunkMergeStrategy,
    ChunkUnit,
    ExtractOptions,
)


def complexity_guard(
    normalized: NormalizedInput,
    options: ExtractOptions,
    settings: Settings,
) -> list[NormalizedInput]:
    """Check size limits and chunk if needed.

    Returns a list of NormalizedInput chunks (single-element list when no
    chunking is needed).
    """
    size_mb = len(normalized.content) / (1024 * 1024)
    max_mb = settings.max_upload_size_mb

    if size_mb <= max_mb:
        return [normalized]

    if not options.allow_chunking:
        raise SizeOrComplexityLimitError(
            f"File '{normalized.original_filename}' is {size_mb:.1f} MB, "
            f"exceeding the {max_mb} MB limit. Enable chunking or reduce file size."
        )

    chunks = chunk_input(normalized, options.chunking)

    if len(chunks) > options.chunking.max_chunks:
        raise SizeOrComplexityLimitError(
            f"File '{normalized.original_filename}' requires {len(chunks)} chunks, "
            f"exceeding the maximum of {options.chunking.max_chunks}."
        )

    return chunks


def chunk_input(
    normalized: NormalizedInput,
    policy: ChunkingPolicy,
) -> list[NormalizedInput]:
    """Split a NormalizedInput according to the chunking policy."""
    unit = _resolve_unit(normalized.source_kind, policy.unit)

    if unit == ChunkUnit.PAGE:
        return _chunk_by_page(normalized, policy)
    elif unit == ChunkUnit.SECTION:
        return _chunk_by_section(normalized, policy)
    else:
        return _chunk_by_character(normalized, policy)


def merge_chunks(
    chunk_outputs: list[str],
    policy: ChunkingPolicy,
) -> str | dict[str, Any] | list[Any]:
    """Reassemble chunk outputs according to the merge strategy."""
    strategy = policy.merge_strategy

    if strategy == ChunkMergeStrategy.CONCAT_TEXT:
        return "\n\n".join(chunk_outputs)

    if strategy == ChunkMergeStrategy.CONCAT_MARKDOWN:
        return "\n\n---\n\n".join(chunk_outputs)

    if strategy == ChunkMergeStrategy.JSON_OBJECT:
        merged: dict[str, Any] = {}
        for output in chunk_outputs:
            try:
                parsed = json.loads(output)
                if isinstance(parsed, dict):
                    merged.update(parsed)
            except (json.JSONDecodeError, TypeError):
                continue
        return merged

    if strategy == ChunkMergeStrategy.JSON_ARRAY:
        merged_list: list[Any] = []
        for output in chunk_outputs:
            try:
                parsed = json.loads(output)
                if isinstance(parsed, list):
                    merged_list.extend(parsed)
                else:
                    merged_list.append(parsed)
            except (json.JSONDecodeError, TypeError):
                continue
        return merged_list

    return "\n\n".join(chunk_outputs)


def _resolve_unit(source_kind: SourceKind, unit: ChunkUnit) -> ChunkUnit:
    if unit != ChunkUnit.AUTO:
        return unit
    if source_kind in (SourceKind.PDF, SourceKind.OFFICE):
        return ChunkUnit.PAGE
    if source_kind == SourceKind.IMAGE:
        return ChunkUnit.PAGE
    return ChunkUnit.SECTION


def _chunk_by_page(
    normalized: NormalizedInput,
    policy: ChunkingPolicy,
) -> list[NormalizedInput]:
    """Split PDF content by page ranges."""
    try:
        doc = pymupdf.open(stream=normalized.content, filetype="pdf")
    except Exception:
        return [normalized]

    total_pages = len(doc)
    if total_pages <= policy.target_size:
        doc.close()
        return [normalized]

    chunks: list[NormalizedInput] = []
    start = 0
    while start < total_pages:
        end = min(start + policy.target_size, total_pages)
        chunk_doc = pymupdf.open()
        chunk_doc.insert_pdf(doc, from_page=start, to_page=end - 1)
        chunks.append(
            NormalizedInput(
                content=chunk_doc.tobytes(),
                source_kind=normalized.source_kind,
                media_type=normalized.media_type,
                original_filename=normalized.original_filename,
            )
        )
        chunk_doc.close()
        start = end - policy.overlap if policy.overlap < (end - start) else end

    doc.close()
    return chunks


def _chunk_by_section(
    normalized: NormalizedInput,
    policy: ChunkingPolicy,
) -> list[NormalizedInput]:
    """Split text content by section boundaries (headings / blank lines)."""
    try:
        text = normalized.content.decode("utf-8")
    except UnicodeDecodeError:
        return _chunk_by_character(normalized, policy)

    sections = re.split(r"\n{2,}|(?=^#{1,6}\s)", text, flags=re.MULTILINE)
    sections = [s.strip() for s in sections if s.strip()]

    if len(sections) <= 1:
        return _chunk_by_character(normalized, policy)

    target = policy.target_size
    chunks: list[NormalizedInput] = []
    current_sections: list[str] = []
    current_size = 0

    for section in sections:
        section_size = len(section)
        if current_size + section_size > target * 1000 and current_sections:
            chunk_text = "\n\n".join(current_sections)
            chunks.append(
                NormalizedInput(
                    content=chunk_text.encode("utf-8"),
                    source_kind=normalized.source_kind,
                    media_type=normalized.media_type,
                    original_filename=normalized.original_filename,
                )
            )
            overlap_sections = (
                current_sections[-policy.overlap:]
                if policy.overlap
                else []
            )
            current_sections = list(overlap_sections)
            current_size = sum(len(s) for s in current_sections)

        current_sections.append(section)
        current_size += section_size

    if current_sections:
        chunk_text = "\n\n".join(current_sections)
        chunks.append(
            NormalizedInput(
                content=chunk_text.encode("utf-8"),
                source_kind=normalized.source_kind,
                media_type=normalized.media_type,
                original_filename=normalized.original_filename,
            )
        )

    return chunks if chunks else [normalized]


def _chunk_by_character(
    normalized: NormalizedInput,
    policy: ChunkingPolicy,
) -> list[NormalizedInput]:
    """Split content by character count."""
    try:
        text = normalized.content.decode("utf-8")
    except UnicodeDecodeError:
        return [normalized]

    char_limit = policy.target_size * 1000
    overlap_chars = policy.overlap * 1000
    total = len(text)

    if total <= char_limit:
        return [normalized]

    chunks: list[NormalizedInput] = []
    n_chunks = (
        math.ceil(total / (char_limit - overlap_chars))
        if char_limit > overlap_chars
        else math.ceil(total / char_limit)
    )
    start = 0

    for _ in range(n_chunks):
        end = min(start + char_limit, total)
        chunk_text = text[start:end]
        chunks.append(
            NormalizedInput(
                content=chunk_text.encode("utf-8"),
                source_kind=normalized.source_kind,
                media_type=normalized.media_type,
                original_filename=normalized.original_filename,
            )
        )
        if end >= total:
            break
        start = end - overlap_chars if overlap_chars < (end - start) else end

    return chunks if chunks else [normalized]
