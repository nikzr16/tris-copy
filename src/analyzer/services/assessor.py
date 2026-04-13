"""Assessment engine — Claude creates structured assessment tasks."""

from __future__ import annotations

import json
from pathlib import Path

import anthropic

from src.analyzer.exceptions import AssessmentCreationError
from src.analyzer.models.context import DocumentContext
from src.analyzer.schemas.assessment import Assessment
from src.analyzer.schemas.config import AnalyzeOptions
from src.config import Settings

_ASSESSMENT_SYSTEM_PROMPT = (
    "You are TRIS, a senior document analysis expert specialising "
    "in tender risk assessment. "
    "Analyze the provided documents and create a structured set of "
    "assessment tasks for sub-agents to complete. "
    "Each assessment must have: a unique id (e.g. 'A1'), a clear title, "
    "specific instructions, "
    "measurable acceptance criteria, and an assigned_agent ('gemini' or 'gpt'). "
    "Alternate assignments between gemini and gpt for load balance. "
    "Return ONLY a JSON array of assessment objects. "
    "No explanation, no markdown fencing.\n\n"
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

    try:
        response = claude_client.messages.create(
            model=settings.claude_model,
            max_tokens=settings.claude_max_tokens,
            temperature=settings.claude_temperature,
            system=_ASSESSMENT_SYSTEM_PROMPT + "\n\n" + system_prompt,
            messages=[{"role": "user", "content": user_message}],
        )
    except Exception as exc:
        raise AssessmentCreationError(
            f"Claude API call failed during assessment creation: {exc}"
        ) from exc

    raw = getattr(response.content[0], "text", "") if response.content else ""
    return _parse_assessments(raw)
