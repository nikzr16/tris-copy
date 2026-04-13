"""Internal enums for the analyzer module."""

from __future__ import annotations

from enum import StrEnum


class AgentRole(StrEnum):
    """The role of a sub-agent in the orchestration pipeline."""

    GEMINI = "gemini"
    GPT = "gpt"
    ANY = "any"


class ReviewVerdict(StrEnum):
    """Claude's verdict on a sub-agent's assessment result."""

    SATISFIED = "satisfied"
    NEEDS_REVISION = "needs_revision"


class AssessmentStatus(StrEnum):
    """Lifecycle status of an assessment result."""

    SUBMITTED = "submitted"
    REVISED = "revised"
    SATISFIED = "satisfied"
    REJECTED = "rejected"
