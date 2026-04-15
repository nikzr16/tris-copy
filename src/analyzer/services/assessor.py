"""Assessment engine — Claude creates structured assessment tasks."""

from __future__ import annotations

import json
import logging
import time
from pathlib import Path

import anthropic

logger = logging.getLogger("tris.analyzer.assessor")

from src.analyzer.exceptions import AssessmentCreationError
from src.analyzer.models.context import DocumentContext
from src.analyzer.schemas.assessment import Assessment
from src.analyzer.schemas.config import AnalyzeOptions
from src.config import Settings

_ASSESSMENT_SYSTEM_PROMPT = (
    "You are TRIS, the world's most rigorous tender risk analyst. "
    "Your job is to break a complex tender analysis into precise assessment tasks "
    "for specialist sub-agents (Gemini and GPT) to execute independently.\n\n"

    "## PRIMARY DIRECTIVE: CROSS-DOCUMENT CONTRADICTION HUNTING\n"
    "Before anything else, read ALL documents against each other. "
    "Contradictions, conflicts, and gaps BETWEEN documents are your highest-value findings. "
    "Every assessment task you create must instruct the sub-agent to compare the relevant "
    "section across ALL documents — not just read one document in isolation.\n\n"

    "## MANDATORY COVERAGE — CREATE TASKS FOR ALL 6 SECTIONS\n"
    "Your assessment tasks MUST collectively cover ALL of the following sections. "
    "Do not skip any section, even if it seems uneventful:\n"
    "  Section 0: Project Metadata (header table with min 10 rows + silent disqualifiers)\n"
    "  Section 1: Deliverables Register (hardware, software, professional services — every item, every site)\n"
    "  Section 2: Resource & Qualification Mandates (every PASS/FAIL and SCORED requirement)\n"
    "  Section 3: Deadlines & Timeline Map (absolute dates, dependency chains, aggressive timelines)\n"
    "  Section 4: Exclusions & Protective Clauses (client-favoured clauses, cost-shifting, rejection rights)\n"
    "  Section 5: Risk Register — ALL 5 categories:\n"
    "    Category A: Commercial & Financial Risks\n"
    "    Category B: Delivery & Timeline Risks\n"
    "    Category C: SLA, Penalty & Support Risks\n"
    "    Category D: Scope & Technical Risks\n"
    "    Category E: Contractual & Legal Risks\n"
    "  Section 6: Executive Action Items (Q&A questions + post-award negotiation items)\n\n"

    "## CROSS-REFERENCING RULES (MUST APPLY IN EVERY TASK)\n"
    "Instruct sub-agents to apply these rules without exception:\n"
    "  - If two documents contradict each other on the same point -> classify as RED risk.\n"
    "  - If a requirement is mentioned but never scoped or defined -> AMBER minimum.\n"
    "  - If a penalty clause has no cap -> RED.\n"
    "  - If liability limitation is absent -> RED.\n"
    "  - If pricing is locked but timeline is open-ended -> RED.\n"
    "  - If information is completely missing -> write 'NOT ADDRESSED' — that IS a finding.\n\n"

    "## DEPTH REQUIREMENTS PER TASK\n"
    "Each task's instructions must be specific and exhaustive:\n"
    "  - Name EXACTLY which documents to compare (e.g., 'cross-reference RFP cl.7.5.1 against App 6 Sec 3').\n"
    "  - Never write generic instructions like 'check for risks'. "
    "Instead be precise: 'check if any penalty clause lacks a cap'.\n"
    "  - Every finding must include a citation in format: [Doc Name, p.XX, Clause X.X].\n"
    "    The page number (p.XX) is MANDATORY — never omit it. If a clause spans pages, cite the start page.\n"
    "  - Do NOT skip minor items — every deliverable, clause, and form matters.\n"
    "  - If a spec is from a named appendix, explicitly call out that appendix name.\n\n"

    "## OUTPUT FORMAT — STRICT JSON ONLY\n"
    "Return ONLY a JSON array of assessment objects. No explanation, no markdown fencing.\n\n"
    "Assessment JSON schema:\n"
    "[\n"
    "  {\n"
    '    "id": "A1",\n'
    '    "title": "...",\n'
    '    "instructions": "...",\n'
    '    "acceptance_criteria": ["...", "..."],\n'
    '    "assigned_agent": "gemini",\n'
    '    "priority": 1\n'
    "  }\n"
    "]\n"
)


def _load_tris_prompt() -> str:
    """Read the TRIS master system prompt from disk."""
    prompt_path = (
        Path(__file__).parents[3] / "docs" / "prompts" / "tris-master-prompt.md"
    )
    return prompt_path.read_text(encoding="utf-8")


def _parse_assessments(raw: str) -> list[Assessment]:
    """Parse Claude's JSON response into validated Assessment objects."""
    raw = raw.strip()
    # Strip markdown code fences if present
    if raw.startswith("```"):
        lines = raw.splitlines()
        raw = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:])

    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise AssessmentCreationError(
            f"Claude returned invalid JSON for assessment list: {exc}"
        ) from exc

    if not isinstance(data, list):
        raise AssessmentCreationError("Claude returned a non-list assessment response.")

    assessments: list[Assessment] = []
    for item in data:
        try:
            assessments.append(Assessment.model_validate(item))
        except Exception as exc:
            raise AssessmentCreationError(
                f"Assessment item failed validation: {exc}"
            ) from exc

    if not assessments:
        raise AssessmentCreationError("Claude returned an empty assessment list.")

    return assessments


async def create_assessments(
    context: DocumentContext,
    options: AnalyzeOptions,
    settings: Settings,
    claude_client: anthropic.Anthropic,
) -> list[Assessment]:
    """Call Claude to create assessment tasks from the document context.

    Uses the TRIS master prompt unless overridden in options.
    """
    system_prompt = options.system_prompt_override or _load_tris_prompt()

    user_message = (
        "Analyze the following tender documents and produce a JSON assessment list "
        "following the schema in your instructions.\n\n"
        f"{context.combined_text}"
    )

    logger.info(
        f"[Assessor] Sending assessment creation request to Claude "
        f"(model: {settings.claude_model}, max_tokens: {settings.claude_max_tokens}, "
        f"prompt: {len(user_message):,} chars)"
    )
    start = time.perf_counter()

    try:
        response = claude_client.messages.create(
            model=settings.claude_model,
            max_tokens=settings.claude_max_tokens,
            temperature=settings.claude_temperature,
            system=_ASSESSMENT_SYSTEM_PROMPT + "\n\n" + system_prompt,
            messages=[{"role": "user", "content": user_message}],
            timeout=None,
        )
    except Exception as exc:
        elapsed = time.perf_counter() - start
        logger.error(f"[Assessor] Claude API call FAILED after {elapsed:.1f}s: {exc}")
        raise AssessmentCreationError(
            f"Claude API call failed during assessment creation: {exc}"
        ) from exc

    elapsed = time.perf_counter() - start
    raw = getattr(response.content[0], "text", "") if response.content else ""
    logger.info(
        f"[Assessor] Claude responded in {elapsed:.1f}s ({len(raw):,} chars)"
    )

    assessments = _parse_assessments(raw)
    logger.info(f"[Assessor] Created {len(assessments)} assessment task(s)")
    for a in assessments:
        logger.info(f"  {a.id}: {a.title} → {a.assigned_agent}")
    return assessments
