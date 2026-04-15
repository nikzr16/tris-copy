"""Pydantic schemas for analyzer API responses."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

from src.analyzer.schemas.assessment import AssessmentResult


class ReportSection(BaseModel):
    """A single section of the final assembled report."""

    section_id: str
    heading: str
    content: str
    source_assessment_id: str


class AnalysisReport(BaseModel):
    """The documentized final output from the main agent."""

    title: str
    summary: str
    sections: list[ReportSection]
    metadata: dict[str, Any] = Field(default_factory=dict)


class AnalyzeResponse(BaseModel):
    """Top-level response for POST /analyze."""

    request_id: str
    document_count: int
    total_assessment_count: int
    review_iterations: int
    status: Literal["completed", "max_iterations_reached", "error"]
    report: AnalysisReport | None = None
    report_path: str | None = None
    assessment_results: list[AssessmentResult]
    errors: list[str] = Field(default_factory=list)
