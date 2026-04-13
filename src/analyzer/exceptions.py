"""Domain exceptions for the analyzer module."""

from __future__ import annotations

from src.common.exceptions import AppError


class AnalyzerError(AppError):
    """Base exception for all analyzer errors."""

    status_code = 422
    error_code = "ANALYZER_ERROR"


class DocumentParseError(AnalyzerError):
    """Failed to parse one or more documents into plain text."""

    status_code = 422
    error_code = "document_parse_error"


class AssessmentCreationError(AnalyzerError):
    """Claude failed to create a valid assessment list."""

    status_code = 502
    error_code = "assessment_creation_error"


class AgentCallError(AnalyzerError):
    """A sub-agent call failed (timeout, API error, invalid response)."""

    status_code = 502
    error_code = "agent_call_error"


class ReviewError(AnalyzerError):
    """Claude failed to produce valid feedback during the review loop."""

    status_code = 502
    error_code = "review_error"


class DocumentizeError(AnalyzerError):
    """Claude failed to assemble the final report."""

    status_code = 502
    error_code = "documentize_error"
