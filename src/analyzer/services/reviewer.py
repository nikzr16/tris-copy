"""Review loop — Claude evaluates sub-agent results and drives iterative refinement."""

from __future__ import annotations

import asyncio
import json
import logging
import time

import anthropic

from src.analyzer.agents.registry import AgentRegistry
from src.analyzer.exceptions import ReviewError
from src.common.concurrency import run_with_concurrency
from src.analyzer.models.context import DocumentContext
from src.analyzer.models.enums import ReviewVerdict
from src.analyzer.schemas.assessment import Assessment, AssessmentResult, Feedback
from src.config import Settings

logger = logging.getLogger("tris.analyzer.reviewer")

_REVIEW_SYSTEM_PROMPT = (
    "You are TRIS Quality Reviewer — the strictest quality gate in the pipeline. "
    "Your job is to evaluate each sub-agent response and decide: satisfied or needs revision.\n\n"

    "## YOU MUST MARK 'needs_revision' IF ANY OF THE FOLLOWING ARE TRUE:\n"
    "  1. Any acceptance criterion is not clearly and fully met.\n"
    "  2. A finding has no citation (every item MUST have [Doc, p.XX, Clause X.X] — page number is mandatory).\n"
    "  3. A contradiction between documents was not flagged (cross-doc checking is mandatory).\n"
    "  4. A missing piece of information was not explicitly written as 'NOT ADDRESSED'.\n"
    "  5. The response uses vague language like 'may', 'could', or 'might be risky' without specifics.\n"
    "  6. A table is missing required columns or rows.\n"
    "  7. The risk severity (RED/AMBER/GREEN) is not assigned or is inconsistent with the rules:\n"
    "     - Two documents contradict → RED always.\n"
    "     - Penalty clause with no cap → RED always.\n"
    "     - Liability limitation absent → RED always.\n"
    "     - Pricing locked but timeline open-ended → RED always.\n\n"

    "## WHEN MARKING 'needs_revision', PROVIDE:\n"
    "  - Specific, actionable issues (not vague feedback like 'more detail needed').\n"
    "  - Revised instructions that tell the agent exactly what to fix or add.\n\n"

    "## ONLY MARK 'satisfied' IF:\n"
    "  - ALL acceptance criteria are genuinely met.\n"
    "  - Every item has a citation with page number in format [Doc, p.XX, Clause X.X].\n"
    "  - All contradictions between documents are flagged.\n"
    "  - NOT ADDRESSED is written for any gap in information.\n\n"

    "Return ONLY a JSON array of feedback objects. No explanation, no markdown fencing.\n\n"
    "Feedback JSON schema:\n"
    "[\n"
    "  {\n"
    '    "assessment_id": "A1",\n'
    '    "verdict": "satisfied",\n'
    '    "issues": [],\n'
    '    "revised_instructions": null\n'
    "  }\n"
    "]\n"
    'verdict must be exactly "satisfied" or "needs_revision".'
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
    settings: Settings,
) -> list[AssessmentResult]:
    """Fan-out assessments to sub-agents concurrently."""

    async def _call(assessment: Assessment) -> AssessmentResult | Exception:
        fb = pending_feedback.get(assessment.id)
        try:
            return await registry.call_agent(assessment, context.combined_text, fb)
        except Exception as exc:
            return exc

    logger.info(
        f"[Delegate] Dispatching {len(assessments)} assessment(s) "
        f"with concurrency={settings.analyze_agent_concurrency}"
    )
    start = time.perf_counter()

    results = await run_with_concurrency(
        assessments,
        settings.analyze_agent_concurrency,
        _call
    )

    elapsed = time.perf_counter() - start
    final: list[AssessmentResult] = []
    errors: list[str] = []
    for r in results:
        if isinstance(r, Exception):
            errors.append(str(r))
        elif isinstance(r, AssessmentResult):
            final.append(r)

    logger.info(
        f"[Delegate] Completed in {elapsed:.1f}s — "
        f"{len(final)} succeeded, {len(errors)} failed"
    )

    if errors:
        for e in errors:
            logger.error(f"[Delegate] Agent error: {e}")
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

    logger.info(
        f"[Review] Sending {len(results)} result(s) to Claude for review "
        f"(message: {len(user_message):,} chars)"
    )
    start = time.perf_counter()

    try:
        response = claude_client.messages.create(
            model=settings.claude_model,
            max_tokens=settings.claude_max_tokens,
            system=_REVIEW_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_message}],
            timeout=None,
        )
    except Exception as exc:
        elapsed = time.perf_counter() - start
        logger.error(f"[Review] Claude review call FAILED after {elapsed:.1f}s: {exc}")
        raise ReviewError(f"Claude review call failed: {exc}") from exc

    elapsed = time.perf_counter() - start
    raw = getattr(response.content[0], "text", "") if response.content else ""
    logger.info(f"[Review] Claude review completed in {elapsed:.1f}s ({len(raw):,} chars)")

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

    logger.info(f"[ReviewLoop] Starting review loop (max {max_iterations} iterations)")

    for iteration in range(1, max_iterations + 1):
        logger.info(f"[ReviewLoop] === Iteration {iteration}/{max_iterations} ===")

        pending = [
            a
            for a in assessments
            if a.id not in current_results
            or current_results[a.id].status != "satisfied"
        ]

        logger.info(f"[ReviewLoop] {len(pending)} pending assessment(s) to process")

        new_results = await _delegate_to_agents(
            pending, context, current_feedback, registry, settings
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

        satisfied_count = sum(
            1 for f in feedback_list if f.verdict == ReviewVerdict.SATISFIED
        )
        logger.info(
            f"[ReviewLoop] Review verdict: {satisfied_count}/{len(feedback_list)} satisfied"
        )

        all_satisfied = all(f.verdict == ReviewVerdict.SATISFIED for f in feedback_list)
        if all_satisfied:
            logger.info(f"[ReviewLoop] All assessments satisfied at iteration {iteration}")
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

        logger.info(
            f"[ReviewLoop] {len(current_feedback)} assessment(s) need revision"
        )

    # Max iterations reached — return whatever we have
    logger.warning(
        f"[ReviewLoop] Max iterations ({max_iterations}) reached — returning best results"
    )
    return list(current_results.values()), max_iterations
