"""Pydantic schemas for assessment tasks and sub-agent results."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from src.analyzer.models.enums import AgentRole, ReviewVerdict


class Assessment(BaseModel):
    """A single assessment task created by the main agent."""

    id: str
    title: str
    instructions: str
    acceptance_criteria: list[str]
    assigned_agent: AgentRole
    priority: int = Field(default=1, ge=1, le=5)


class AssessmentResult(BaseModel):
    """A sub-agent's response to a single assessment."""

    assessment_id: str
    agent: AgentRole
    version: int = Field(default=1, ge=1)
    content: str
    status: Literal["submitted", "revised", "satisfied", "rejected"]


class Feedback(BaseModel):
    """Main agent's feedback on a sub-agent's result."""

    assessment_id: str
    verdict: ReviewVerdict
    issues: list[str]
    revised_instructions: str | None = None
