"""Agent registry — manages sub-agent calls for the review loop."""

from __future__ import annotations

import asyncio
import logging
import time

import google.genai.types as genai_types
import openai

from src.analyzer.exceptions import AgentCallError
from src.analyzer.models.enums import AgentRole
from src.analyzer.schemas.assessment import Assessment, AssessmentResult, Feedback
from src.config import Settings
from src.extractor.dependencies import get_gemini_client

logger = logging.getLogger("tris.analyzer.agents")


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


_GEMINI_RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}
_GEMINI_MAX_RETRIES = 3
_GEMINI_RETRY_DELAYS = [20, 40, 60]  # seconds between attempts


def _is_retryable_gemini_error(exc: Exception) -> bool:
    """Return True if the exception is a transient Gemini server error worth retrying."""
    exc_str = str(exc)
    # Match HTTP status codes in the error message
    for code in _GEMINI_RETRYABLE_STATUS_CODES:
        if str(code) in exc_str:
            return True
    # Match known error class names / keywords
    retryable_keywords = [
        "ServerError", "ServiceUnavailable", "UNAVAILABLE",
        "high demand", "rate limit", "quota", "retry",
        "ResourceExhausted", "DeadlineExceeded",
    ]
    return any(kw.lower() in exc_str.lower() for kw in retryable_keywords)


async def _call_gemini(
    assessment: Assessment,
    document_context: str,
    feedback: Feedback | None,
    settings: Settings,
) -> str:
    """Call Gemini directly to fulfill an assessment.

    Retries up to _GEMINI_MAX_RETRIES times on transient server errors (e.g. 503)
    with a sleep delay between attempts. Timeout errors and permanent failures
    are not retried.
    """
    client = get_gemini_client()
    prompt = _build_agent_prompt(assessment, document_context, feedback)
    timeout = settings.analyze_gemini_timeout_seconds

    last_exc: Exception | None = None

    for attempt in range(1, _GEMINI_MAX_RETRIES + 1):
        logger.info(
            f"[Gemini] Assessment '{assessment.id}' — attempt {attempt}/{_GEMINI_MAX_RETRIES} "
            f"(prompt: {len(prompt):,} chars, timeout: {timeout}s)"
        )
        start = time.perf_counter()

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
                timeout=timeout,
            )
            elapsed = time.perf_counter() - start
            text = response.text or ""
            logger.info(
                f"[Gemini] Assessment '{assessment.id}' — completed in {elapsed:.1f}s "
                f"(response: {len(text):,} chars)"
            )
            return text

        except asyncio.TimeoutError:
            elapsed = time.perf_counter() - start
            logger.error(
                f"[Gemini] Assessment '{assessment.id}' — TIMED OUT after {elapsed:.1f}s "
                f"(limit was {timeout}s) — not retrying"
            )
            raise AgentCallError(
                f"Gemini failed for assessment '{assessment.id}': "
                f"TimeoutError after {elapsed:.1f}s (limit: {timeout}s)"
            )

        except Exception as exc:
            elapsed = time.perf_counter() - start
            last_exc = exc

            if _is_retryable_gemini_error(exc) and attempt < _GEMINI_MAX_RETRIES:
                sleep_secs = _GEMINI_RETRY_DELAYS[attempt - 1]
                logger.warning(
                    f"[Gemini] Assessment '{assessment.id}' — transient error on attempt "
                    f"{attempt}/{_GEMINI_MAX_RETRIES} after {elapsed:.1f}s: {exc!r}. "
                    f"Sleeping {sleep_secs}s before retry..."
                )
                await asyncio.sleep(sleep_secs)
                continue

            # Non-retryable or final attempt
            logger.error(
                f"[Gemini] Assessment '{assessment.id}' — FAILED on attempt "
                f"{attempt}/{_GEMINI_MAX_RETRIES} after {elapsed:.1f}s: {exc!r}"
            )
            raise AgentCallError(
                f"Gemini failed for assessment '{assessment.id}': {exc!r}"
            ) from exc

    # All retries exhausted
    raise AgentCallError(
        f"Gemini failed for assessment '{assessment.id}' after {_GEMINI_MAX_RETRIES} attempts: {last_exc!r}"
    )



async def _call_gpt(
    assessment: Assessment,
    document_context: str,
    feedback: Feedback | None,
    settings: Settings,
    openai_client: openai.OpenAI,
) -> str:
    """Call GPT directly to fulfill an assessment."""
    prompt = _build_agent_prompt(assessment, document_context, feedback)

    logger.info(
        f"[GPT] Assessment '{assessment.id}' — sending request "
        f"(prompt: {len(prompt):,} chars)"
    )
    start = time.perf_counter()

    try:
        response = await asyncio.to_thread(
            openai_client.chat.completions.create,
            model=settings.gpt_model,
            max_completion_tokens=settings.gpt_max_tokens,
            temperature=settings.gpt_temperature,
            messages=[{"role": "user", "content": prompt}],
        )
        elapsed = time.perf_counter() - start
        text = response.choices[0].message.content or ""
        logger.info(
            f"[GPT] Assessment '{assessment.id}' — completed in {elapsed:.1f}s "
            f"(response: {len(text):,} chars)"
        )
        return text
    except Exception as exc:
        elapsed = time.perf_counter() - start
        logger.error(
            f"[GPT] Assessment '{assessment.id}' — FAILED after {elapsed:.1f}s: {exc!r}"
        )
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
