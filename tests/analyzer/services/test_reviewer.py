"""Tests for the review loop (reviewer.py)."""

from __future__ import annotations

import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

from src.analyzer.models.context import DocumentContext, ParsedDocument
from src.analyzer.models.enums import AgentRole
from src.analyzer.schemas.assessment import Assessment, AssessmentResult
from src.analyzer.services.reviewer import run_review_loop
from src.extractor.models.enums import SourceKind


def _context() -> DocumentContext:
    return DocumentContext(
        request_id="req-1",
        documents=[ParsedDocument("doc-1", "a.txt", SourceKind.TEXT, "text", 1)],
        combined_text="text",
        total_characters=4,
        total_pages=1,
    )


def _assessment(id: str = "A1", agent: AgentRole = AgentRole.GEMINI) -> Assessment:
    return Assessment(
        id=id,
        title="Test",
        instructions="Do something.",
        acceptance_criteria=["It's done."],
        assigned_agent=agent,
    )


def _mock_registry(content: str = "done") -> MagicMock:
    registry = MagicMock()
    result = AssessmentResult(
        assessment_id="A1",
        agent=AgentRole.GEMINI,
        content=content,
        status="submitted",
    )
    registry.call_agent = AsyncMock(return_value=result)
    return registry


def _mock_settings(max_iter: int = 3) -> MagicMock:
    s = MagicMock()
    s.claude_model = "claude-test"
    s.claude_max_tokens = 1024
    s.analyze_max_review_iterations = max_iter
    s.analyze_agent_concurrency = 4
    return s


def _mock_claude_satisfied() -> MagicMock:
    raw = json.dumps(
        [
            {
                "assessment_id": "A1",
                "verdict": "satisfied",
                "issues": [],
                "revised_instructions": None,
            }
        ]
    )
    client = MagicMock()
    client.messages.create.return_value = SimpleNamespace(
        content=[SimpleNamespace(text=raw)]
    )
    return client


def _mock_claude_needs_revision_then_satisfied() -> MagicMock:
    revision_raw = json.dumps(
        [
            {
                "assessment_id": "A1",
                "verdict": "needs_revision",
                "issues": ["Missing detail"],
                "revised_instructions": "Add more detail.",
            }
        ]
    )
    satisfied_raw = json.dumps(
        [
            {
                "assessment_id": "A1",
                "verdict": "satisfied",
                "issues": [],
                "revised_instructions": None,
            }
        ]
    )
    client = MagicMock()
    client.messages.create.side_effect = [
        SimpleNamespace(content=[SimpleNamespace(text=revision_raw)]),
        SimpleNamespace(content=[SimpleNamespace(text=satisfied_raw)]),
    ]
    return client


class TestRunReviewLoop:
    async def test_satisfied_on_first_iteration(self) -> None:
        results, iters = await run_review_loop(
            [_assessment()],
            _context(),
            _mock_settings(),
            _mock_claude_satisfied(),
            _mock_registry(),
        )
        assert iters == 1
        assert results[0].status == "satisfied"

    async def test_needs_revision_then_satisfied(self) -> None:
        results, iters = await run_review_loop(
            [_assessment()],
            _context(),
            _mock_settings(max_iter=3),
            _mock_claude_needs_revision_then_satisfied(),
            _mock_registry(),
        )
        assert iters == 2

    async def test_max_iterations_stops_loop(self) -> None:
        revision_raw = json.dumps(
            [
                {
                    "assessment_id": "A1",
                    "verdict": "needs_revision",
                    "issues": ["x"],
                    "revised_instructions": None,
                }
            ]
        )
        client = MagicMock()
        client.messages.create.return_value = SimpleNamespace(
            content=[SimpleNamespace(text=revision_raw)]
        )
        results, iters = await run_review_loop(
            [_assessment()],
            _context(),
            _mock_settings(max_iter=2),
            client,
            _mock_registry(),
        )
        assert iters == 2
