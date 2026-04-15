"""MCP sub-agent: Gemini — fulfills assessment tasks via the MCP tool protocol."""

from __future__ import annotations

import asyncio

import google.genai.types as genai_types
from mcp.server.fastmcp import FastMCP

from src.config import get_settings
from src.extractor.dependencies import get_gemini_client

mcp = FastMCP("gemini-agent")


def _build_agent_prompt(
    title: str,
    instructions: str,
    document_context: str,
    acceptance_criteria: list[str],
    feedback: str | None,
) -> str:
    """Build the full prompt for Gemini to fulfill an assessment."""
    criteria_block = "\n".join(f"- {c}" for c in acceptance_criteria)
    feedback_block = ""
    if feedback:
        feedback_block = (
            f"\n\n## Revision Feedback\n{feedback}\n\n"
            "Please revise your response accordingly."
        )
    return (
        f"# Assessment: {title}\n\n"
        f"## Instructions\n{instructions}\n\n"
        f"## Acceptance Criteria\n{criteria_block}"
        f"{feedback_block}\n\n"
        f"## Document Context\n{document_context}"
    )


@mcp.tool()
def fulfill_assessment(
    assessment_id: str,
    title: str,
    instructions: str,
    document_context: str,
    acceptance_criteria: list[str],
    feedback: str | None = None,
) -> str:
    """Fulfill an assessment task using Gemini."""
    settings = get_settings()
    client = get_gemini_client()

    prompt = _build_agent_prompt(
        title, instructions, document_context, acceptance_criteria, feedback
    )

    response = asyncio.get_event_loop().run_until_complete(
        asyncio.wait_for(
            asyncio.to_thread(
                client.models.generate_content,
                model=settings.gemini_model,
                contents=[prompt],
                config=genai_types.GenerateContentConfig(
                    temperature=settings.gemini_temperature,
                ),
            ),
            timeout=settings.analyze_gemini_timeout_seconds,
        )
    )
    return response.text or ""


if __name__ == "__main__":
    mcp.run()
