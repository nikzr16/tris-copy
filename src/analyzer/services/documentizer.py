"""Documentizer — Claude assembles the final TRIS report from satisfied results."""

from __future__ import annotations

import logging
import time

import anthropic

from src.analyzer.exceptions import DocumentizeError
from src.analyzer.models.context import DocumentContext
from src.analyzer.schemas.assessment import Assessment, AssessmentResult
from src.analyzer.schemas.response import AnalysisReport, ReportSection
from src.config import Settings

logger = logging.getLogger("tris.analyzer.documentizer")

_DOCUMENTIZE_SYSTEM_PROMPT = (
    "You are TRIS. Assemble all assessment outputs into a single, cohesive, professional TRIS report. "
    "Follow this EXACT structure — do not deviate.\n\n"

    "## REPORT STRUCTURE (MANDATORY — IN THIS ORDER)\n\n"

    "**1. Report Header Block**\n"
    "Start with:\n"
    "  # TENDER RISK & INTELLIGENCE SCAN (TRIS)\n"
    "  ## [Tender Name] — Single-Pass Assessment\n"
    "  Then a metadata block listing: Tender name, TRIS Date (today), documents consumed, "
    "and a note if any referenced documents were not available.\n\n"

    "**2. SECTION 0 — PROJECT METADATA**\n"
    "A table with AT LEAST 10 rows: tender name, number, client, issuance date, briefing date, "
    "closing date/time, project duration, price validity, performance bond, payment terms, currency, "
    "submission method, key contacts, silent disqualifiers, and any optionality asymmetry. "
    "Every row needs a Citation column and a TRIS Note column. "
    "Flag contradictions directly in the TRIS Note column.\n\n"

    "**3. SECTION 1 — DELIVERABLES REGISTER**\n"
    "Three sub-tables: A. Hardware Supply, B. Software Licences, C. Professional Services. "
    "Show quantity per site in separate columns. Do NOT summarise or skip any item.\n\n"

    "**4. SECTION 2 — RESOURCE & QUALIFICATION MANDATES**\n"
    "Table with columns: Requirement, Pass/Fail or Scored, Citation, TRIS Note. "
    "Every mandatory form, cert, declaration, and personnel role must appear.\n\n"

    "**5. SECTION 3 — DEADLINES & TIMELINE MAP**\n"
    "Table with columns: Event, Date/Time, Stated or Implied, Citation. "
    "After the table, add flagged notes on aggressive timelines and dependency chains.\n\n"

    "**6. SECTION 4 — EXCLUSIONS & PROTECTIVE CLAUSES**\n"
    "Start with this paragraph in italics verbatim:\n"
    "*It's the tender's weapons inventory against us. Before we rate risks (Section 5), we first need "
    "to lay out every mechanism the client has written in that lets them shift cost, walk away, penalise, "
    "or control us. MB Management can see at a glance how one-sided the tender architecture is. Without it, "
    "the Risk Register (Section 5) would feel like opinions. With it, every RED/AMBER rating traces back to "
    "a specific clause with a page reference. It turns \"we think this is risky\" into \"here's the exact "
    "sentence that makes it risky.\" It's the evidence base. Section 4 shows the landmines, Section 5 tells "
    "you how big the explosion is.*\n\n"
    "Then a table with columns: Clause/Protection for Client, Citation, Why It Matters.\n\n"

    "**7. SECTION 5 — RISK REGISTER (THE MAIN EVENT)**\n"
    "Five category sub-tables (A through E). For each risk:\n"
    "  | # | Risk / Bear Trap | Severity | Citation | TRIS Recommendation |\n"
    "Number risks SEQUENTIALLY across all categories (1, 2, 3... never restart per category). "
    "After all categories, add a Risk Count Summary table:\n"
    "  | Severity | Count |\n"
    "  | RED | X |\n"
    "  | AMBER | X |\n"
    "  | GREEN | X |\n"
    "  | TOTAL | X |\n"
    "Then a breakdown by category.\n\n"

    "**8. SECTION 6 — EXECUTIVE ACTION ITEMS**\n"
    "Two ranked tables: A. Q&A questions (with back-ref to risk #). B. Post-award negotiation items.\n\n"

    "**9. TRIS BOTTOM LINE**\n"
    "A short plain-language verdict (4-6 lines) covering:\n"
    "  - Is the tender biddable and/or signable as-is?\n"
    "  - The single biggest commercial risk.\n"
    "  - The single biggest technical risk.\n"
    "  - Immediate actions before the next deadline.\n\n"

    "## STYLE RULES\n"
    "  - Use markdown tables throughout.\n"
    "  - Every finding must have a citation in format [Doc, p.XX, Clause X.X]. Page number (p.XX) is MANDATORY — never omit it.\n"
    "  - Be blunt. Do NOT soften findings. Do NOT use marketing language.\n"
    "  - If information is missing, write 'NOT ADDRESSED' — that IS a finding.\n"
    "  - Start your response directly with the # heading. No preamble.\n"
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

    logger.info(
        f"[Documentize] Assembling final report from {len(results)} result(s) "
        f"(message: {len(user_message):,} chars)"
    )
    start = time.perf_counter()

    try:
        response = claude_client.messages.create(
            model=settings.claude_model,
            max_tokens=settings.claude_max_tokens,
            system=_DOCUMENTIZE_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_message}],
            timeout=None,
        )
    except Exception as exc:
        elapsed = time.perf_counter() - start
        logger.error(f"[Documentize] Claude call FAILED after {elapsed:.1f}s: {exc}")
        raise DocumentizeError(f"Claude documentize call failed: {exc}") from exc

    elapsed = time.perf_counter() - start
    report_text = getattr(response.content[0], "text", "") if response.content else ""
    logger.info(
        f"[Documentize] Report assembled in {elapsed:.1f}s ({len(report_text):,} chars)"
    )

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
