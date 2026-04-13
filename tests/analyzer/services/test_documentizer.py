"""Tests for the documentizer service."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock

from src.analyzer.models.context import DocumentContext, ParsedDocument
from src.analyzer.models.enums import AgentRole
from src.analyzer.schemas.assessment import Assessment, AssessmentResult
from src.analyzer.services.documentizer import documentize
from src.extractor.models.enums import SourceKind


def _context() -> DocumentContext:
    return DocumentContext(
        request_id="req-1",
        documents=[ParsedDocument("doc-1", "rfp.pdf", SourceKind.PDF, "text", 10)],
        combined_text="text",
        total_characters=4,
        total_pages=10,
    )


def _mock_claude(report_text: str) -> MagicMock:
    client = MagicMock()
    client.messages.create.return_value = SimpleNamespace(
        content=[SimpleNamespace(text=report_text)]
    )
    return client


def _mock_settings() -> MagicMock:
    s = MagicMock()
    s.claude_model = "claude-test"
    s.claude_max_tokens = 16384
    return s


class TestDocumentize:
    async def test_produces_report(self) -> None:
        assessments = [
            Assessment(
                id="A1",
                title="Risk Register",
                instructions="Find risks.",
                acceptance_criteria=["Min 5"],
                assigned_agent=AgentRole.GPT,
            )
        ]
        results = [
            AssessmentResult(
                assessment_id="A1",
                agent=AgentRole.GPT,
                content="# Risk Register\n\nRisk 1: Payment terms...",
                status="satisfied",
            )
        ]

        report_text = "# TRIS Report\n\n## Summary\n\nThis is the full report."
        client = _mock_claude(report_text)

        report = await documentize(
            assessments, results, _context(), _mock_settings(), client
        )

        assert report.title == "TENDER RISK & INTELLIGENCE SCAN (TRIS)"
        assert report.summary == report_text
        assert len(report.sections) == 1
        assert report.sections[0].heading == "Risk Register"

    async def test_metadata_populated(self) -> None:
        assessments = [
            Assessment(
                id="A1",
                title="T",
                instructions="i",
                acceptance_criteria=[],
                assigned_agent=AgentRole.GEMINI,
            )
        ]
        results = [
            AssessmentResult(
                assessment_id="A1",
                agent=AgentRole.GEMINI,
                content="done",
                status="satisfied",
            )
        ]
        report = await documentize(
            assessments, results, _context(), _mock_settings(), _mock_claude("report")
        )
        assert report.metadata["document_count"] == 1
        assert report.metadata["total_pages"] == 10
