"""Normalized input ready for Gemini consumption."""

from __future__ import annotations

from dataclasses import dataclass

from src.extractor.models.enums import SourceKind


@dataclass
class NormalizedInput:
    content: bytes
    source_kind: SourceKind
    media_type: str
    original_filename: str
