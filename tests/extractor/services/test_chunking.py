"""Tests for the complexity guard and chunking service."""

from __future__ import annotations

import pymupdf
import pytest
from src.config import Settings
from src.extractor.exceptions import SizeOrComplexityLimitError
from src.extractor.models.enums import SourceKind
from src.extractor.models.normalized import NormalizedInput
from src.extractor.schemas.options import (
    ChunkingPolicy,
    ChunkMergeStrategy,
    ExtractOptions,
)
from src.extractor.services.chunking import (
    chunk_input,
    complexity_guard,
    merge_chunks,
)


@pytest.fixture
def settings(monkeypatch: pytest.MonkeyPatch) -> Settings:
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setenv("MAX_UPLOAD_SIZE_MB", "1")
    return Settings()


def _normalized(
    content: bytes = b"small",
    source_kind: SourceKind = SourceKind.TEXT,
    media_type: str = "text/plain",
) -> NormalizedInput:
    return NormalizedInput(
        content=content,
        source_kind=source_kind,
        media_type=media_type,
        original_filename="test.txt",
    )


def _make_pdf(num_pages: int) -> bytes:
    doc = pymupdf.open()
    for i in range(num_pages):
        page = doc.new_page(width=100, height=100)
        page.insert_text((10, 50), f"Page {i + 1}")
    data = doc.tobytes()
    doc.close()
    return data


def test_small_file_passes_through(settings: Settings) -> None:
    options = ExtractOptions()
    n = _normalized()
    result = complexity_guard(n, options, settings)
    assert len(result) == 1
    assert result[0] is n


def test_oversized_without_chunking_raises(settings: Settings) -> None:
    options = ExtractOptions(allow_chunking=False)
    big_content = b"x" * (2 * 1024 * 1024)
    n = _normalized(content=big_content)

    with pytest.raises(SizeOrComplexityLimitError, match="exceeding the 1 MB limit"):
        complexity_guard(n, options, settings)


def test_oversized_with_chunking_splits(settings: Settings) -> None:
    options = ExtractOptions(
        allow_chunking=True,
        chunking=ChunkingPolicy(
            enabled=True,
            target_size=100,
            overlap=0,
            max_chunks=100,
        ),
    )
    big_text = "a" * (2 * 1024 * 1024)
    n = _normalized(content=big_text.encode(), source_kind=SourceKind.TEXT)

    result = complexity_guard(n, options, settings)
    assert len(result) > 1


def test_exceeding_max_chunks_raises(settings: Settings) -> None:
    options = ExtractOptions(
        allow_chunking=True,
        chunking=ChunkingPolicy(
            enabled=True,
            target_size=1,
            overlap=0,
            max_chunks=2,
        ),
    )
    big_text = "a" * (2 * 1024 * 1024)
    n = _normalized(content=big_text.encode(), source_kind=SourceKind.TEXT)

    with pytest.raises(SizeOrComplexityLimitError, match="exceeding the maximum"):
        complexity_guard(n, options, settings)


def test_pdf_page_chunking() -> None:
    pdf_bytes = _make_pdf(10)
    n = _normalized(
        content=pdf_bytes, source_kind=SourceKind.PDF, media_type="application/pdf"
    )
    policy = ChunkingPolicy(target_size=3, overlap=0, max_chunks=20)

    chunks = chunk_input(n, policy)
    assert len(chunks) == 4  # ceil(10/3) = 4


def test_pdf_page_chunking_with_overlap() -> None:
    pdf_bytes = _make_pdf(10)
    n = _normalized(
        content=pdf_bytes, source_kind=SourceKind.PDF, media_type="application/pdf"
    )
    policy = ChunkingPolicy(target_size=5, overlap=1, max_chunks=20)

    chunks = chunk_input(n, policy)
    assert len(chunks) >= 2


def test_text_section_chunking() -> None:
    sections = [f"# Section {i}\n\n{'x' * 600}" for i in range(20)]
    text = "\n\n".join(sections)
    n = _normalized(content=text.encode(), source_kind=SourceKind.TEXT)
    policy = ChunkingPolicy(target_size=1, overlap=0, max_chunks=50)

    chunks = chunk_input(n, policy)
    assert len(chunks) >= 2


def test_merge_concat_text() -> None:
    policy = ChunkingPolicy(merge_strategy=ChunkMergeStrategy.CONCAT_TEXT)
    result = merge_chunks(["part1", "part2"], policy)
    assert result == "part1\n\npart2"


def test_merge_concat_markdown() -> None:
    policy = ChunkingPolicy(merge_strategy=ChunkMergeStrategy.CONCAT_MARKDOWN)
    result = merge_chunks(["part1", "part2"], policy)
    assert result == "part1\n\n---\n\npart2"


def test_merge_json_object() -> None:
    policy = ChunkingPolicy(merge_strategy=ChunkMergeStrategy.JSON_OBJECT)
    result = merge_chunks(['{"a": 1}', '{"b": 2}'], policy)
    assert result == {"a": 1, "b": 2}


def test_merge_json_array() -> None:
    policy = ChunkingPolicy(merge_strategy=ChunkMergeStrategy.JSON_ARRAY)
    result = merge_chunks(['[1, 2]', '[3, 4]'], policy)
    assert result == [1, 2, 3, 4]


def test_single_page_pdf_no_chunking() -> None:
    pdf_bytes = _make_pdf(1)
    n = _normalized(
        content=pdf_bytes, source_kind=SourceKind.PDF, media_type="application/pdf"
    )
    policy = ChunkingPolicy(target_size=10, overlap=0, max_chunks=20)

    chunks = chunk_input(n, policy)
    assert len(chunks) == 1
