"""Agent registry — manages sub-agent calls for the review loop."""

from __future__ import annotations

import asyncio

import google.genai.types as genai_types
import openai

from src.analyzer.exceptions import AgentCallError
from src.analyzer.models.enums import AgentRole
from src.analyzer.schemas.assessment import Assessment, AssessmentResult, Feedback
from src.config import Settings
from src.extractor.dependencies import get_gemini_client


def _build_agent_prompt(
    assessment: Assessment,
    document_context: str,
    feedback: Feedback | None,
) -> str:
    """Build the fulfillment prompt for a sub-agent."""
    criteria_block = "\n".join(f"- {c}" for c in assessment.acceptance_criteria)
    feedback_block = (
        "\n\n## Revision Feedback from Reviewer\n"
        "Issues found:\n"
        + "\n".join(f"- {i}" for i in feedback.issues)
        + (
            f"\n\nRevised instructions: {feedback.revised_instructions}"
            if feedback.revised_instructions
            else ""
        )
        + "\n\nPlease revise your response to address ALL issues above."
        if feedback
        else ""
    )
    return (
        f"# Assessment Task: {assessment.title}\n\n"
        f"## Instructions\n{assessment.instructions}\n\n"
        f"## Acceptance Criteria\n{criteria_block}"
        f"{feedback_block}\n\n"
        f"## Document Context\n{document_context}"
    )


async def _call_gemini(
    assessment: Assessment,
    document_context: str,
    feedback: Feedback | None,
    settings: Settings,
) -> str:
    """Call Gemini directly to fulfill an assessment."""
    client = get_gemini_client()
    prompt = _build_agent_prompt(assessment, document_context, feedback)
    try:
        response = await asyncio.wait_for(
            asyncio.to_thread(
                client.models.generate_content,
                model=settings.gemini_model,
                contents=[prompt],
                config=genai_types.GenerateContentConfig(
                    temperature=settings.gemini_temperature,
                ),
            ),
            timeout=settings.gemini_request_timeout_seconds,
        )
        return response.text or ""
    except Exception as exc:
        raise AgentCallError(
            f"Gemini failed for assessment '{assessment.id}': {exc!r}"
        ) from exc


async def _call_gpt(
    assessment: Assessment,
    document_context: str,
    feedback: Feedback | None,
    settings: Settings,
    openai_client: openai.OpenAI,
) -> str:
    """Call GPT directly to fulfill an assessment."""
    prompt = _build_agent_prompt(assessment, document_context, feedback)
    try:
        response = await asyncio.to_thread(
            openai_client.chat.completions.create,
            model=settings.gpt_model,
            max_completion_tokens=settings.gpt_max_tokens,
            temperature=settings.gpt_temperature,
            messages=[{"role": "user", "content": prompt}],
        )
        return response.choices[0].message.content or ""
    except Exception as exc:
        raise AgentCallError(
            f"GPT failed for assessment '{assessment.id}': {exc!r}"
        ) from exc


class AgentRegistry:
    """Manages available sub-agents and routes assessment calls to them."""

    def __init__(
        self,
        settings: Settings,
        openai_client: openai.OpenAI,
    ) -> None:
        self._settings = settings
        self._openai_client = openai_client
        self._round_robin_index = 0

    def _resolve_role(self, role: AgentRole) -> AgentRole:
        """Resolve AgentRole.ANY to a concrete agent via round-robin."""
        if role != AgentRole.ANY:
            return role
        agents = [AgentRole.GEMINI, AgentRole.GPT]
        chosen = agents[self._round_robin_index % len(agents)]
        self._round_robin_index += 1
        return chosen

    async def call_agent(
        self,
        assessment: Assessment,
        document_context: str,
        feedback: Feedback | None = None,
    ) -> AssessmentResult:
        """Route an assessment to the appropriate sub-agent and return the result."""
        role = self._resolve_role(assessment.assigned_agent)

        if role == AgentRole.GEMINI:
            content = await _call_gemini(
                assessment, document_context, feedback, self._settings
            )
        else:
            content = await _call_gpt(
                assessment,
                document_context,
                feedback,
                self._settings,
                self._openai_client,
            )

        return AssessmentResult(
            assessment_id=assessment.id,
            agent=role,
            content=content,
            status="submitted",
        )
