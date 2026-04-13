"""Documentizer — Claude assembles the final TRIS report from satisfied results."""

from __future__ import annotations

import anthropic

from src.analyzer.exceptions import DocumentizeError
from src.analyzer.models.context import DocumentContext
from src.analyzer.schemas.assessment import Assessment, AssessmentResult
from src.analyzer.schemas.response import AnalysisReport, ReportSection
from src.config import Settings

_DOCUMENTIZE_SYSTEM_PROMPT = (
    "You are TRIS. Assemble the following assessment outputs "
    "into a single, cohesive TRIS report. "
    "Structure it with: an executive summary, then one section per "
    "assessment (using the assessment title as the heading). "
    "Use markdown formatting throughout. Be blunt and precise — "
    "do not soften findings. "
    "Start your response directly with the report title "
    "(e.g. '# TENDER RISK & INTELLIGENCE SCAN (TRIS)'). "
    "Do not add preamble or commentary outside the report."
)


def _build_documentize_message(
    assessments: list[Assessment],
    results: list[AssessmentResult],
) -> str:
    """Build the assembly prompt from all satisfied results."""
    assessment_map = {a.id: a for a in assessments}
    lines = ["# Assessment Results to Assemble\n"]
    for result in sorted(results, key=lambda r: r.assessment_id):
        a = assessment_map.get(result.assessment_id)
        title = a.title if a else result.assessment_id
        lines.append(f"## {title}\n\n{result.content}\n")
    return "\n".join(lines)


async def documentize(
    assessments: list[Assessment],
    results: list[AssessmentResult],
    context: DocumentContext,
    settings: Settings,
    claude_client: anthropic.Anthropic,
) -> AnalysisReport:
    """Assemble satisfied assessment results into a structured AnalysisReport."""
    user_message = _build_documentize_message(assessments, results)

    try:
        response = claude_client.messages.create(
            model=settings.claude_model,
            max_tokens=settings.claude_max_tokens,
            system=_DOCUMENTIZE_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_message}],
        )
    except Exception as exc:
        raise DocumentizeError(f"Claude documentize call failed: {exc}") from exc

    report_text = getattr(response.content[0], "text", "") if response.content else ""

    # Build lightweight section list from results
    assessment_map = {a.id: a for a in assessments}
    sections = [
        ReportSection(
            section_id=r.assessment_id,
            heading=assessment_map[r.assessment_id].title
            if r.assessment_id in assessment_map
            else r.assessment_id,
            content=r.content,
            source_assessment_id=r.assessment_id,
        )
        for r in results
        if r.assessment_id in assessment_map
    ]

    return AnalysisReport(
        title="TENDER RISK & INTELLIGENCE SCAN (TRIS)",
        summary=report_text,
        sections=sections,
        metadata={
            "document_count": len(context.documents),
            "total_pages": context.total_pages,
            "total_characters": context.total_characters,
        },
    )
