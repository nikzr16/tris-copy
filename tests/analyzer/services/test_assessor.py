"""Tests for the assessment engine (assessor.py)."""

from __future__ import annotations

import json
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
from src.analyzer.exceptions import AssessmentCreationError
from src.analyzer.models.context import DocumentContext, ParsedDocument
from src.analyzer.models.enums import AgentRole
from src.analyzer.schemas.config import AnalyzeOptions
from src.analyzer.services.assessor import _parse_assessments, create_assessments
from src.extractor.models.enums import SourceKind


def _context() -> DocumentContext:
    return DocumentContext(
        request_id="req-1",
        documents=[
            ParsedDocument(
                document_id="doc-1",
                filename="rfp.pdf",
                source_kind=SourceKind.PDF,
                text="Tender text here.",
                page_count=5,
            )
        ],
        combined_text="### Document: rfp.pdf\n\nTender text here.",
        total_characters=100,
        total_pages=5,
    )


def _settings() -> MagicMock:
    s = MagicMock()
    s.claude_model = "claude-test"
    s.claude_max_tokens = 1024
    s.claude_temperature = 0.0
    return s


def _mock_claude(response_text: str) -> MagicMock:
    content_block = SimpleNamespace(text=response_text)
    response = SimpleNamespace(content=[content_block])
    client = MagicMock()
    client.messages.create.return_value = response
    return client


class TestParseAssessments:
    def test_valid_json_list(self) -> None:
        raw = json.dumps(
            [
                {
                    "id": "A1",
                    "title": "Risk Register",
                    "instructions": "Find all risks.",
                    "acceptance_criteria": ["Min 5 risks"],
                    "assigned_agent": "gemini",
                    "priority": 1,
                }
            ]
        )
        result = _parse_assessments(raw)
        assert len(result) == 1
        assert result[0].id == "A1"

    def test_strips_markdown_fences(self) -> None:
        raw = (
            "```json\n"
            '[{"id":"A1","title":"t","instructions":"i","acceptance_criteria":[],"assigned_agent":"gpt","priority":1}]\n'
            "```"
        )
        result = _parse_assessments(raw)
        assert result[0].assigned_agent == AgentRole.GPT

    def test_invalid_json_raises(self) -> None:
        with pytest.raises(AssessmentCreationError, match="invalid JSON"):
            _parse_assessments("not-json")

    def test_empty_list_raises(self) -> None:
        with pytest.raises(AssessmentCreationError, match="empty"):
            _parse_assessments("[]")


class TestCreateAssessments:
    async def test_returns_assessments(self) -> None:
        raw = json.dumps(
            [
                {
                    "id": "A1",
                    "title": "Deliverables",
                    "instructions": "List all deliverables.",
                    "acceptance_criteria": ["Complete list"],
                    "assigned_agent": "gemini",
                    "priority": 1,
                }
            ]
        )
        client = _mock_claude(raw)
        with patch(
            "src.analyzer.services.assessor._load_tris_prompt", return_value="prompt"
        ):
            result = await create_assessments(
                _context(), AnalyzeOptions(), _settings(), client
            )
        assert len(result) == 1
        assert result[0].title == "Deliverables"
