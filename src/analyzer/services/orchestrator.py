"""End-to-end orchestration — coordinates the full TRIS analysis pipeline."""

from __future__ import annotations

import logging
import time

import anthropic
import openai

from src.analyzer.agents.registry import AgentRegistry
from src.analyzer.models.context import DocumentContext
from src.analyzer.schemas.assessment import Assessment
from src.analyzer.schemas.config import AnalyzeOptions
from src.analyzer.schemas.response import AnalyzeResponse
from src.analyzer.services.assessor import create_assessments
from src.analyzer.services.documentizer import documentize
from src.analyzer.services.parser import parse_batch
from src.analyzer.services.reviewer import run_review_loop
from src.config import Settings
from src.extractor.models.file_info import FileInfo

logger = logging.getLogger("tris.analyzer")


async def analyze_documents(
    request_id: str,
    file_infos: list[FileInfo],
    options: AnalyzeOptions,
    settings: Settings,
    claude_client: anthropic.Anthropic,
    openai_client: openai.OpenAI,
) -> AnalyzeResponse:
    """Full multi-agent analysis pipeline.

    Stages: parse → assess → review loop → documentize → respond.
    """
    start_time = time.perf_counter()
    logger.info(f"Starting TRIS analysis pipeline for request {request_id}...")

    registry = AgentRegistry(settings=settings, openai_client=openai_client)

    errors: list[str] = []
    context: DocumentContext | None = None
    assessments: list[Assessment] = []
    results = []
    iterations = 0
    report = None
    status = "error"

    try:
        # 1. Parse all documents to plain text
        context = await parse_batch(request_id, file_infos, settings)

        # 2. Create assessments (Claude)
        assessments = await create_assessments(
            context, options, settings, claude_client
        )

        # 3. Run review loop
        max_iter = (
            options.max_review_iterations or settings.analyze_max_review_iterations
        )
        settings_override = settings.model_copy(
            update={"analyze_max_review_iterations": max_iter}
        )
        results, iterations = await run_review_loop(
            assessments, context, settings_override, claude_client, registry
        )

        # 4. Documentize
        report = await documentize(
            assessments, results, context, settings, claude_client
        )

        # 5. Determine completion status
        unsatisfied = [r for r in results if r.status != "satisfied"]
        status = "max_iterations_reached" if unsatisfied else "completed"

    except Exception as exc:
        logger.error(f"Analysis pipeline failed: {exc}", exc_info=True)
        errors.append(str(exc))
        status = "error"

    elapsed = time.perf_counter() - start_time
    logger.info(
        f"TRIS analysis pipeline completed in {elapsed:.2f} seconds. Status: {status}"
    )

    return AnalyzeResponse(
        request_id=request_id,
        document_count=len(context.documents) if context else 0,
        total_assessment_count=len(assessments),
        review_iterations=iterations,
        status=status,
        report=report,
        assessment_results=results,
        errors=errors,
    )
