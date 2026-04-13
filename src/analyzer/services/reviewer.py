"""Review loop — Claude evaluates sub-agent results and drives iterative refinement."""

from __future__ import annotations

import asyncio
import json

import anthropic

from src.analyzer.agents.registry import AgentRegistry
from src.analyzer.exceptions import ReviewError
from src.analyzer.models.context import DocumentContext
from src.analyzer.models.enums import ReviewVerdict
from src.analyzer.schemas.assessment import Assessment, AssessmentResult, Feedback
from src.config import Settings

_REVIEW_SYSTEM_PROMPT = (
    "You are TRIS reviewer. Evaluate each sub-agent response against "
    "its acceptance criteria. "
    "Return ONLY a JSON array of feedback objects. "
    "No explanation, no markdown fencing.\n\n"
    "Feedback JSON schema:\n"
    "[\n"
    "  {\n"
    '    "assessment_id": "A1",\n'
    '    "verdict": "satisfied",\n'
    '    "issues": [],\n'
    '    "revised_instructions": null\n'
    "  }\n"
    "]\n"
    'verdict must be exactly "satisfied" or "needs_revision".\n'
    "Be strict: only mark satisfied if ALL acceptance criteria are genuinely met."
)


def _build_review_user_message(
    assessments: list[Assessment],
    results: list[AssessmentResult],
    context: DocumentContext,
) -> str:
    """Build the user message for Claude's review call."""
    assessment_map = {a.id: a for a in assessments}
    lines = ["# Assessment Results to Review\n"]
    for result in results:
        a = assessment_map.get(result.assessment_id)
        if not a:
            continue
        criteria_block = "\n".join(f"  - {c}" for c in a.acceptance_criteria)
        lines.append(
            f"## Assessment {result.assessment_id}: {a.title}\n"
            f"**Acceptance Criteria:**\n{criteria_block}\n\n"
            f"**Sub-agent response (v{result.version}):**\n{result.content}\n"
        )
    return "\n".join(lines)


def _parse_feedback(raw: str) -> list[Feedback]:
    """Parse Claude's review JSON into validated Feedback objects."""
    raw = raw.strip()
    if raw.startswith("```"):
        lines = raw.splitlines()
        raw = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:])

    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ReviewError(f"Claude returned invalid JSON during review: {exc}") from exc

    feedback_list: list[Feedback] = []
    for item in data:
        try:
            feedback_list.append(Feedback.model_validate(item))
        except Exception as exc:
            raise ReviewError(f"Feedback item failed validation: {exc}") from exc

    return feedback_list


async def _delegate_to_agents(
    assessments: list[Assessment],
    context: DocumentContext,
    pending_feedback: dict[str, Feedback],
    registry: AgentRegistry,
) -> list[AssessmentResult]:
    """Fan-out assessments to sub-agents concurrently."""

    async def _call(assessment: Assessment) -> AssessmentResult:
        fb = pending_feedback.get(assessment.id)
        return await registry.call_agent(assessment, context.combined_text, fb)

    results = await asyncio.gather(
        *[_call(a) for a in assessments], return_exceptions=True
    )

    final: list[AssessmentResult] = []
    errors: list[str] = []
    for r in results:
        if isinstance(r, Exception):
            errors.append(str(r))
        elif isinstance(r, AssessmentResult):
            final.append(r)

    if errors:
        raise ReviewError(f"{len(errors)} agent call(s) failed: {'; '.join(errors)}")

    return final


async def _review_results(
    assessments: list[Assessment],
    results: list[AssessmentResult],
    context: DocumentContext,
    claude_client: anthropic.Anthropic,
    settings: Settings,
) -> list[Feedback]:
    """Send all results to Claude for evaluation, return list of Feedback."""
    user_message = _build_review_user_message(assessments, results, context)

    try:
        response = claude_client.messages.create(
            model=settings.claude_model,
            max_tokens=4096,
            system=_REVIEW_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_message}],
        )
    except Exception as exc:
        raise ReviewError(f"Claude review call failed: {exc}") from exc

    raw = getattr(response.content[0], "text", "") if response.content else ""
    return _parse_feedback(raw)


async def run_review_loop(
    assessments: list[Assessment],
    context: DocumentContext,
    settings: Settings,
    claude_client: anthropic.Anthropic,
    registry: AgentRegistry,
) -> tuple[list[AssessmentResult], int]:
    """Run the assess → review → feedback loop until satisfied or max iterations.

    Returns (final_results, iterations_used).
    """
    max_iterations = settings.analyze_max_review_iterations
    current_results: dict[str, AssessmentResult] = {}
    current_feedback: dict[str, Feedback] = {}

    for iteration in range(1, max_iterations + 1):
        pending = [
            a
            for a in assessments
            if a.id not in current_results
            or current_results[a.id].status != "satisfied"
        ]

        new_results = await _delegate_to_agents(
            pending, context, current_feedback, registry
        )

        for result in new_results:
            result.version = iteration
            current_results[result.assessment_id] = result

        feedback_list = await _review_results(
            assessments,
            list(current_results.values()),
            context,
            claude_client,
            settings,
        )

        all_satisfied = all(f.verdict == ReviewVerdict.SATISFIED for f in feedback_list)
        if all_satisfied:
            for r in current_results.values():
                r.status = "satisfied"
            return list(current_results.values()), iteration

        current_feedback = {
            f.assessment_id: f
            for f in feedback_list
            if f.verdict != ReviewVerdict.SATISFIED
        }
        for r in current_results.values():
            if r.assessment_id in current_feedback:
                r.status = "revised"

    # Max iterations reached — return whatever we have
    return list(current_results.values()), max_iterations
