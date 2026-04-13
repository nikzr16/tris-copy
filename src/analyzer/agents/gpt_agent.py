"""MCP sub-agent: GPT — fulfills assessment tasks via the MCP tool protocol."""

from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from src.analyzer.dependencies import get_openai_client
from src.config import get_settings

mcp = FastMCP("gpt-agent")


def _build_agent_prompt(
    title: str,
    instructions: str,
    document_context: str,
    acceptance_criteria: list[str],
    feedback: str | None,
) -> str:
    """Build the full prompt for GPT to fulfill an assessment."""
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
    """Fulfill an assessment task using GPT."""
    settings = get_settings()
    client = get_openai_client()

    prompt = _build_agent_prompt(
        title, instructions, document_context, acceptance_criteria, feedback
    )

    response = client.chat.completions.create(
        model=settings.gpt_model,
        max_completion_tokens=settings.gpt_max_tokens,
        temperature=settings.gpt_temperature,
        messages=[{"role": "user", "content": prompt}],
    )
    return response.choices[0].message.content or ""


if __name__ == "__main__":
    mcp.run()
