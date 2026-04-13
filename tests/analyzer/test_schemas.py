"""Tests for analyzer Pydantic schemas."""

from __future__ import annotations

import pytest
from pydantic import ValidationError
from src.analyzer.models.enums import AgentRole, ReviewVerdict
from src.analyzer.schemas.assessment import Assessment, AssessmentResult, Feedback
from src.analyzer.schemas.response import AnalysisReport, AnalyzeResponse, ReportSection


class TestAssessmentSchema:
    def test_valid_assessment(self) -> None:
        a = Assessment(
            id="A1",
            title="Risk Register",
            instructions="Identify all risks.",
            acceptance_criteria=["Min 5 risks", "Each has severity"],
            assigned_agent=AgentRole.GEMINI,
        )
        assert a.id == "A1"
        assert a.assigned_agent == AgentRole.GEMINI
        assert a.priority == 1

    def test_priority_bounds(self) -> None:
        with pytest.raises(ValidationError):
            Assessment(
                id="A1",
                title="t",
                instructions="i",
                acceptance_criteria=[],
                assigned_agent=AgentRole.GPT,
                priority=6,
            )


class TestAssessmentResultSchema:
    def test_valid_result(self) -> None:
        r = AssessmentResult(
            assessment_id="A1",
            agent=AgentRole.GPT,
            content="Risk analysis complete.",
            status="submitted",
        )
        assert r.version == 1
        assert r.status == "submitted"

    def test_invalid_status(self) -> None:
        with pytest.raises(ValidationError):
            AssessmentResult(
                assessment_id="A1",
                agent=AgentRole.GEMINI,
                content="x",
                status="unknown",  # type: ignore[arg-type]
            )


class TestFeedbackSchema:
    def test_satisfied_feedback(self) -> None:
        f = Feedback(
            assessment_id="A1",
            verdict=ReviewVerdict.SATISFIED,
            issues=[],
        )
        assert f.revised_instructions is None

    def test_needs_revision_feedback(self) -> None:
        f = Feedback(
            assessment_id="A1",
            verdict=ReviewVerdict.NEEDS_REVISION,
            issues=["Missing severity ratings"],
            revised_instructions="Add severity column to each risk.",
        )
        assert f.verdict == ReviewVerdict.NEEDS_REVISION


class TestAnalyzeResponseSchema:
    def test_minimal_response(self) -> None:
        r = AnalyzeResponse(
            request_id="req-1",
            document_count=2,
            total_assessment_count=5,
            review_iterations=1,
            status="completed",
            assessment_results=[],
        )
        assert r.report is None
        assert r.errors == []

    def test_response_with_report(self) -> None:
        section = ReportSection(
            section_id="A1",
            heading="Risk Register",
            content="## Risks\n...",
            source_assessment_id="A1",
        )
        report = AnalysisReport(
            title="TRIS",
            summary="Full report text.",
            sections=[section],
        )
        r = AnalyzeResponse(
            request_id="req-2",
            document_count=1,
            total_assessment_count=3,
            review_iterations=2,
            status="completed",
            report=report,
            assessment_results=[],
        )
        assert r.report is not None
        assert len(r.report.sections) == 1
