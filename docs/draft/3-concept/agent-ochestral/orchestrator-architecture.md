# Agent Orchestration Architecture — Draft

> **Type:** Draft | **Status:** Design phase | **Date:** 2026-04-08

## 1. Vision

Build a multi-provider AI orchestration layer where a **Main AI Agent** (Claude, via Claude Agent SDK) produces document assessments, then sends them to **Consultant Agents** for independent review. Each consultant is a **`ConsultantMcp`** — a provider-agnostic MCP server that acts as an independent agent with its own context, conversation history, and tools. Under the hood each `ConsultantMcp` makes direct API calls to any model provider (OpenAI, Gemini, Claude, Mistral, etc.) using standard API keys. The system iterates in a **consensus loop** until all parties converge or a maximum iteration count is reached.

This enables the "multiple AI opinion" pattern — the same document set is evaluated from different model perspectives, producing a higher-confidence final output than any single model could achieve alone.

## 2. Reference Diagram

See `image.png` (in this directory) for the whiteboard sketch. The flow is:

```
tender docs ──┐
              ├──► Main AI Agent ──► V1 assessment ──┬──► ConsultantMcp A (Claude API)
prompts ──────┘    (Claude Agent     │                ├──► ConsultantMcp B (OpenAI API)
                    SDK Engine)      │                └──► ConsultantMcp C (Gemini API)
                         ▲           │        each has own context + tools
                         │           ▼
                         │    V1 feedback from all consultants
                         │           │
                         └───────────┘
                      Main AI revises → V2 assessment
                      Share V2 with consultants → V2 feedback
                      (consultants remember round 1 context)
                      ...loop until consensus...
                      → Final assessment
```

### The Assessment Loop

1. Main AI generates **V1 assessment** (V1-ss) from tender docs + prompts.
2. Main AI shares V1-ss with all consultant agents.
3. Each consultant produces **V1 feedback** (V1-ss-rs) — critiques, disagreements, missed items.
4. Main AI incorporates feedback and generates **V2 assessment** (V2-ss).
5. Main AI shares V2-ss with consultants.
6. Consultants produce **V2 feedback** (V2-ss-rs).
7. Loop continues until:
   - All consultants report no material disagreements (consensus), OR
   - Maximum iteration count is reached (configurable, default: 3).
8. Main AI produces the **Final assessment** with a confidence/consensus summary.

## 3. Provider Architecture

### 3.1 Why Multi-Provider?

| Reason | Detail |
|---|---|
| **Diverse reasoning** | Different model architectures catch different things. GPT excels at certain pattern recognition; Gemini has strong document grounding; Claude has nuanced risk reasoning. |
| **Reduced blind spots** | A risk that one model consistently misses may be caught by another. |
| **Confidence calibration** | When all three models flag the same risk, confidence is high. When they disagree, that signals ambiguity worth flagging to the human reviewer. |
| **Vendor resilience** | No single-provider dependency for the analysis pipeline. |

### 3.2 Main Orchestrator: Claude Agent SDK

The Main AI Agent runs on the **Claude Agent SDK** (`claude-agent-sdk` Python package). It is the conductor — it owns the assessment lifecycle, decides when to consult, and produces the final output.

```python
from claude_agent_sdk import query, ClaudeAgentOptions

# Each ConsultantMcp exposes itself as an independent MCP server (see Section 3.3)
consultant_mcp_servers = {
    c.config.name: c.as_mcp_server() for c in consultants
}

# Tool names follow the pattern: mcp__<consultant-name>__review
consultant_tool_names = [
    f"mcp__{c.config.name}__review" for c in consultants
]

async for message in query(
    prompt=orchestration_prompt,
    options=ClaudeAgentOptions(
        system_prompt=tris_persona,
        allowed_tools=["Read", "Glob", "Grep"] + consultant_tool_names,
        mcp_servers=consultant_mcp_servers,
        hooks=hooks,
        max_turns=80,
    ),
):
    ...
```

Key design choices:
- Claude (Opus or Sonnet) as the main orchestrator because it handles complex multi-step reasoning and tool orchestration natively via the Agent SDK.
- The TRIS persona (`docs/draft/1-references/CLAUDE 1.md`) is injected as the `system_prompt`.
- The TRIS master prompt (`docs/draft/1-references/new-master-prompt.md`) is included in the user prompt alongside the extracted document content.
- Each consultant is a **separate MCP server** with its own name, context, and tool surface. The orchestrator sees them as independent peers, not tools on a shared server.
- Adding or removing a consultant changes only the workflow YAML — no orchestrator code changes required.

### 3.3 Consultant Agents: The ConsultantMcp Component

Each consultant agent is a **`ConsultantMcp`** — a provider-agnostic MCP server that acts as an **independent agent** with its own context, conversation history, and tool access. Under the hood it makes direct API calls to any model provider (OpenAI, Gemini, Claude, Mistral, etc.) using standard API keys, but to the orchestrator it appears as a self-contained MCP server with a stable tool interface.

#### Why MCP per Consultant?

Making each consultant a full MCP server rather than a thin API wrapper gives every consultant:

| Capability | What it enables |
|---|---|
| **Own context / conversation history** | The consultant remembers prior rounds. In round 2 it can say "I previously flagged Risk #7 — the revision addresses my concern." No need to re-send the full history each call. |
| **Tool access** | A consultant can use tools (search documents, recall its own prior feedback, query external data) just like the main orchestrator can. |
| **Agentic multi-step reasoning** | The consultant can think, call tools, observe results, and iterate internally before returning its verdict — not limited to a single completion call. |
| **Provider independence** | The MCP interface is the same regardless of which model backs the consultant. Swap providers without touching orchestrator code. |
| **Isolation** | Each consultant runs in its own MCP server context. One consultant's failure or timeout doesn't corrupt another's state. |

#### ConsultantMcp — Provider-Agnostic Agent

The `ConsultantMcp` is an MCP server component that:

1. Accepts a provider name, model, API key, persona, and list of tools it can use.
2. Maintains its own **conversation context** across consensus rounds.
3. Makes **direct API calls** to the provider's SDK using the API key.
4. Exposes a standard MCP tool interface (`review`, `get_history`) to the orchestrator.
5. Returns a standardised `ConsultantFeedback` response regardless of which provider backs it.

```python
from src.orchestrator.services.consultant_mcp import ConsultantMcp, ConsultantMcpConfig

# Each consultant is a full MCP agent with its own context
claude_consultant = ConsultantMcp(ConsultantMcpConfig(
    name="claude-reviewer",
    provider="claude",
    model="claude-sonnet-4-20250514",
    api_key=settings.anthropic_api_key,
    persona=balanced_risk_reviewer_prompt,
    temperature=0.1,
    tools=["search_documents", "recall_prior_feedback"],
    max_context_turns=20,
))

openai_consultant = ConsultantMcp(ConsultantMcpConfig(
    name="openai-reviewer",
    provider="openai",
    model="gpt-5.4",
    api_key=settings.openai_api_key,
    persona=pessimistic_reviewer_prompt,
    temperature=0.1,
    tools=["search_documents", "recall_prior_feedback"],
    max_context_turns=20,
))

gemini_consultant = ConsultantMcp(ConsultantMcpConfig(
    name="gemini-reviewer",
    provider="gemini",
    model="gemini-2.5-pro",
    api_key=settings.gemini_api_key,
    persona=optimistic_reviewer_prompt,
    temperature=0.1,
    tools=["search_documents", "recall_prior_feedback"],
    max_context_turns=20,
))
```

#### Architecture of a ConsultantMcp Instance

Each `ConsultantMcp` instance is a self-contained MCP server:

```
┌─────────────────────────────────────────────────────────┐
│  ConsultantMcp("openai-reviewer")                       │
│                                                         │
│  ┌─────────────┐  ┌──────────────┐  ┌───────────────┐  │
│  │ MCP Tools   │  │ Context      │  │ Provider      │  │
│  │             │  │ Store        │  │ Adapter       │  │
│  │ • review    │  │              │  │               │  │
│  │ • get_      │  │ • round 1   │  │ _call_openai  │  │
│  │   history   │  │   messages   │  │ (API key      │  │
│  │ • search_   │  │ • round 2   │  │  auth)        │  │
│  │   documents │  │   messages   │  │               │  │
│  │ • recall_   │  │ • tool call  │  │ Dispatches to │  │
│  │   prior_    │  │   results    │  │ any provider  │  │
│  │   feedback  │  │              │  │ in registry   │  │
│  └──────┬──────┘  └──────┬───────┘  └───────┬───────┘  │
│         │                │                   │          │
│         └────────────────┴───────────────────┘          │
│                     Agent Loop                          │
│              (reason → tool → observe → respond)        │
└─────────────────────────────────────────────────────────┘
```

#### ConsultantMcp Class

```python
class ConsultantMcp:
    """Provider-agnostic consultant MCP server with its own context."""

    def __init__(self, config: ConsultantMcpConfig) -> None:
        self.config = config
        self._provider_fn = _PROVIDER_REGISTRY[config.provider]
        self._context = ConversationContext(max_turns=config.max_context_turns)
        self._tools = self._build_tools(config.tools)

    async def review(
        self,
        assessment: str,
        documents_summary: str,
        focus_area: str = "",
        round_number: int = 1,
    ) -> ConsultantFeedback:
        """Run a full agent loop: reason, use tools, produce feedback."""
        prompt = build_review_prompt(assessment, documents_summary, focus_area)
        self._context.add_user_message(prompt, round_number=round_number)

        raw = await self._run_agent_loop(prompt)

        self._context.add_assistant_message(raw, round_number=round_number)
        return parse_consultant_feedback(raw, source=self.config.name)

    async def _run_agent_loop(self, prompt: str) -> str:
        """Multi-step agentic loop: call provider, handle tool use, iterate."""
        messages = self._context.to_messages(system=self.config.persona)
        while True:
            response = await self._provider_fn(
                self.config, messages, tools=self._tools,
            )
            if response.has_tool_calls:
                tool_results = await self._execute_tools(response.tool_calls)
                messages.extend(tool_results)
                continue
            return response.text

    def get_history(self) -> list[dict]:
        """Return the full conversation history for this consultant."""
        return self._context.to_dict()

    def reset(self) -> None:
        """Clear context between analysis runs."""
        self._context.clear()

    def as_mcp_server(self) -> McpServer:
        """Expose this consultant as an MCP server for the orchestrator."""
        return build_mcp_server(self)

# ── Provider implementations (direct API calls with tool support) ────

async def _call_openai(
    config: ConsultantMcpConfig, messages: list[dict], tools: list | None = None,
) -> ProviderResponse:
    from openai import AsyncOpenAI

    client = AsyncOpenAI(api_key=config.api_key)
    kwargs: dict[str, Any] = {
        "model": config.model,
        "messages": messages,
        "temperature": config.temperature,
    }
    if tools:
        kwargs["tools"] = [t.to_openai_schema() for t in tools]
    response = await client.chat.completions.create(**kwargs)
    return ProviderResponse.from_openai(response)

async def _call_gemini(
    config: ConsultantMcpConfig, messages: list[dict], tools: list | None = None,
) -> ProviderResponse:
    from google import genai

    client = genai.Client(api_key=config.api_key)
    kwargs: dict[str, Any] = {
        "model": config.model,
        "contents": messages_to_gemini_contents(messages),
        "config": {
            "system_instruction": config.persona,
            "temperature": config.temperature,
        },
    }
    if tools:
        kwargs["config"]["tools"] = [t.to_gemini_schema() for t in tools]
    response = await client.aio.models.generate_content(**kwargs)
    return ProviderResponse.from_gemini(response)

async def _call_claude(
    config: ConsultantMcpConfig, messages: list[dict], tools: list | None = None,
) -> ProviderResponse:
    from anthropic import AsyncAnthropic

    client = AsyncAnthropic(api_key=config.api_key)
    kwargs: dict[str, Any] = {
        "model": config.model,
        "max_tokens": 8192,
        "system": config.persona,
        "messages": messages,
        "temperature": config.temperature,
    }
    if tools:
        kwargs["tools"] = [t.to_anthropic_schema() for t in tools]
    response = await client.messages.create(**kwargs)
    return ProviderResponse.from_anthropic(response)

_PROVIDER_REGISTRY: dict[str, ProviderCallFn] = {
    "openai": _call_openai,
    "gemini": _call_gemini,
    "claude": _call_claude,
}
```

#### Exposing ConsultantMcp to the Orchestrator

Each `ConsultantMcp` exposes itself as an MCP server via `as_mcp_server()`. The orchestrator registers all consultant MCP servers and calls them through the standard SDK tool interface:

```python
from claude_agent_sdk import create_sdk_mcp_server

def build_mcp_server(consultant: ConsultantMcp) -> McpServer:
    """Build an MCP server from a ConsultantMcp instance."""

    @tool(
        "review",
        f"Send the assessment to {consultant.config.name} for agentic review. "
        f"The consultant has its own context and can use tools to search documents.",
        {"assessment": str, "documents_summary": str, "focus_area": str,
         "round_number": int},
    )
    async def _review(args: dict[str, Any]) -> dict[str, Any]:
        feedback = await consultant.review(
            args["assessment"], args["documents_summary"],
            args.get("focus_area", ""), args.get("round_number", 1),
        )
        return {"content": [{"type": "text", "text": feedback.raw_text}]}

    @tool(
        "get_history",
        f"Retrieve the full conversation history for {consultant.config.name}.",
        {},
    )
    async def _get_history(args: dict[str, Any]) -> dict[str, Any]:
        history = consultant.get_history()
        return {"content": [{"type": "text", "text": json.dumps(history)}]}

    return create_sdk_mcp_server(
        name=consultant.config.name,
        version="1.0.0",
        tools=[_review, _get_history],
    )
```

#### Context Across Consensus Rounds

Because each `ConsultantMcp` maintains its own `ConversationContext`, the consultant **remembers** prior rounds without the orchestrator re-sending the full history:

```
Round 1:
  Orchestrator → consultant.review(V1_assessment, docs, round=1)
  ConsultantMcp stores: [system prompt, user: V1 review request, assistant: V1 feedback]

Round 2:
  Orchestrator → consultant.review(V2_assessment, docs, round=2)
  ConsultantMcp context now contains round 1 + round 2 messages
  The consultant can reference its own prior feedback:
    "In my round 1 review I flagged Risk #7 as RED. The V2 revision
     addresses my concern — downgrading to AMBER."

Round 3 (if needed):
  Full context of rounds 1-3. Consultant can track how its feedback
  was incorporated (or ignored) across iterations.
```

The `reset()` method clears context between separate analysis runs (different document sets).

#### Consultant-Scoped Tools

Each `ConsultantMcp` can be given its own set of tools that it uses internally during its agent loop:

| Tool | Purpose |
|---|---|
| `search_documents` | Search the extracted document text for specific clauses, terms, or sections |
| `recall_prior_feedback` | Query this consultant's own feedback from earlier rounds |
| `compare_versions` | Diff two assessment versions to see what changed |
| `lookup_regulation` | (Future) Query external regulatory databases |

These tools run **inside** the consultant's agent loop — they are not exposed to the main orchestrator. The orchestrator only sees the `review` and `get_history` MCP tools.

#### Design Comparison

| Aspect | Old design (single-turn API wrapper) | New design (ConsultantMcp agent) |
|---|---|---|
| **Context** | Stateless — every call starts fresh | Stateful — remembers prior rounds |
| **Tool use** | None — single completion call | Consultant has its own tools (search, recall, compare) |
| **Reasoning** | One-shot response | Multi-step agent loop (reason → tool → observe → respond) |
| **Provider logic** | Centralised in provider functions | Centralised in `_PROVIDER_REGISTRY` (unchanged) |
| **MCP interface** | Optional adapter | Core identity — each consultant is an MCP server |
| **Adding a provider** | Register one function in `_PROVIDER_REGISTRY` | Same — register one function in `_PROVIDER_REGISTRY` |
| **Testing** | Test `.review()` directly | Test `.review()` directly + test agent loop with mock tools |

### 3.4 Default Configuration

The recommended default setup uses three `ConsultantMcp` instances — one per provider — each running as an independent MCP agent with its own context:

```
Main Orchestrator (Claude Opus via Agent SDK)
  │
  │  Each consultant is a separate MCP server (own context + tools).
  │  All use direct API calls — provider is just a config value.
  │
  ├── claude-reviewer      → ConsultantMcp(provider="claude",  model="claude-sonnet-4-20250514")
  │                           MCP server with own context │ Anthropic API (ANTHROPIC_API_KEY)
  │
  ├── openai-reviewer      → ConsultantMcp(provider="openai",  model="gpt-5.4")
  │                           MCP server with own context │ OpenAI API (OPENAI_API_KEY)
  │
  └── gemini-reviewer      → ConsultantMcp(provider="gemini",  model="gemini-2.5-pro")
                              MCP server with own context │ Gemini API (GEMINI_API_KEY)
```

All three consultants are structurally identical — the only differences are configuration values (`provider`, `model`, `api_key`, `persona`, `tools`). Each maintains its own conversation history across consensus rounds. Swapping a provider or adding a fourth consultant is a YAML change, not a code change.

## 4. Consensus Loop Design

### 4.1 Loop Mechanics

The consensus loop is driven by the **Main AI's reasoning**, not by hard-coded control flow. The orchestrator's system prompt instructs it to:

1. Generate the initial assessment following the TRIS template.
2. Call each consultant tool with the assessment and relevant context.
3. Analyze the feedback from all consultants.
4. Decide whether to revise:
   - If any consultant raised a **material disagreement** (new RED/AMBER risk, factual correction, missed clause) → revise and re-consult.
   - If feedback is only stylistic or confirmatory → accept and finalize.
5. Repeat until consensus or iteration limit.

This is implemented via the orchestrator's **system prompt instructions**, not via external loop control. The Claude Agent SDK's agentic loop naturally supports this — the orchestrator reasons, calls tools, observes results, and decides next steps.

### 4.2 Consensus Detection

Each consultant's feedback is structured to include:

```markdown
## Consultant Feedback

### Agreement
- [List items where the consultant agrees with the assessment]

### Disagreements
- [List items where the consultant disagrees, with reasoning]

### Missed Items
- [New risks or findings the assessment did not cover]

### Severity Overrides
- [Items where the consultant would change the severity rating]

### Verdict
- CONSENSUS: No material changes needed
- REVISE: Material changes recommended (see Disagreements/Missed Items)
```

The orchestrator checks each consultant's **Verdict** field. If all consultants return `CONSENSUS`, the loop ends. If any returns `REVISE`, the orchestrator incorporates the feedback and re-runs.

### 4.3 Convergence Safeguards

| Safeguard | Value | Purpose |
|---|---|---|
| `max_consensus_rounds` | 3 | Prevents infinite loops |
| `max_turns` (Agent SDK) | 80 | Hard cap on total orchestrator turns |
| `max_budget_usd` (Agent SDK) | configurable | Cost ceiling for the entire run |
| Diminishing threshold | Round 3+ only revises for RED items | Forces convergence on later rounds |

### 4.4 What the Final Output Contains

The final assessment includes:

1. **The TRIS report** (Sections 0-6 per `docs/draft/1-references/new-master-prompt.md`).
2. **Consensus metadata:**
   - Number of rounds required.
   - Which consultants were used and their models.
   - Items where all consultants agreed (high confidence).
   - Items where consultants disagreed (flagged for human review).
   - Items added by consultants that weren't in the original assessment.
3. **Per-consultant attribution** for transparency.

## 5. Consultant Prompt Design

All consultants — regardless of provider — receive the same structured prompt template. This ensures feedback is comparable across providers.

```markdown
You are an independent AI consultant reviewing a tender risk assessment.

## Your Role
You are reviewing an assessment produced by another AI system.
Your job is NOT to produce your own assessment from scratch.
Your job IS to:
1. Verify factual accuracy against the source documents provided.
2. Identify risks that the assessment MISSED.
3. Challenge severity ratings that seem too high or too low.
4. Flag logical inconsistencies in the assessment's reasoning.
5. Confirm items you agree with.

## Source Material
{documents_summary}

## Assessment to Review
{assessment}

## Focus Area (if specified)
{focus_area}

## Required Output Format
[structured feedback template as defined in Section 4.2]
```

The `documents_summary` field contains the extracted text from the tender documents (produced by the existing `src/extractor/` module). All consultants — regardless of provider — receive the same `documents_summary` text in their prompt via the `ConsultantMcp.review()` call. Because each `ConsultantMcp` maintains its own context, the documents are only sent in the first round; subsequent rounds can reference them from the consultant's conversation history.

## 6. Configuration & Customization

### 6.1 Workflow Configuration (YAML)

Each analysis workflow is defined in a YAML file. Users can create new workflows or override the defaults.

```yaml
# workflows/tris_tender.yaml

name: tris_tender_analysis
description: TRIS tender risk assessment with multi-provider consensus

orchestrator:
  provider: claude
  model: opus
  persona: tris                          # references prompt template
  master_prompt: tris_single_pass_v1     # references prompt template
  max_turns: 80
  max_budget_usd: 10.0

consensus:
  enabled: true
  max_rounds: 3
  convergence_rule: all_consensus        # or "majority_consensus"
  final_round_threshold: red_only        # only revise for RED on last round

consultants:
  - name: claude-reviewer
    provider: claude                     # uses Anthropic API with ANTHROPIC_API_KEY
    model: claude-sonnet-4-20250514
    persona: balanced_risk_reviewer
    temperature: 0.1
    tools: [search_documents, recall_prior_feedback]
    max_context_turns: 20               # conversation history depth

  - name: openai-reviewer
    provider: openai                     # uses OpenAI API with OPENAI_API_KEY
    model: gpt-4o
    persona: pessimistic_reviewer
    temperature: 0.1
    tools: [search_documents, recall_prior_feedback]
    max_context_turns: 20

  - name: gemini-reviewer
    provider: gemini                     # uses Gemini API with GEMINI_API_KEY
    model: gemini-2.5-pro
    persona: optimistic_reviewer
    temperature: 0.1
    tools: [search_documents, recall_prior_feedback]
    max_context_turns: 20

prompts:
  tris:
    source: docs/draft/1-references/CLAUDE 1.md
  tris_single_pass_v1:
    source: docs/draft/1-references/new-master-prompt.md
  balanced_risk_reviewer:
    inline: |
      You are a balanced risk assessor. Consider both favorable and
      unfavorable interpretations. Rate risks based on probability AND impact.
  pessimistic_reviewer:
    inline: |
      You are a paranoid contracts lawyer. Every ambiguity is a trap.
      If a clause CAN be interpreted against the bidder, it WILL be.
  optimistic_reviewer:
    inline: |
      You review tender documents with a commercially optimistic lens.
      Where clauses are ambiguous, interpret in the bidder's favor.
      Flag only genuine showstoppers as RED.
```

### 6.2 What Is Customizable

| Layer | How to Customize | Example |
|---|---|---|
| **Workflow** | Create a new YAML file | `workflows/proposal_review.yaml` for proposal reviews instead of tender analysis |
| **Consultants** | Add/remove/modify entries in the `consultants` list | Add a fourth consultant, swap GPT-4o for GPT-4o-mini |
| **Personas** | Define new prompt templates inline or as file references | A "technical-reviewer" persona focused on specs |
| **Consensus rules** | Change `max_rounds`, `convergence_rule`, `final_round_threshold` | Require only majority agreement instead of full consensus |
| **Models** | Change `model` per consultant or for the orchestrator | Use cheaper models for initial rounds, expensive for final |
| **Providers** | Swap `provider` per consultant; register new providers in `_PROVIDER_REGISTRY` | Replace OpenAI with Mistral, add Cohere, etc. |
| **Consultant tools** | Change which tools each `ConsultantMcp` can use internally | Give a consultant `lookup_regulation` for external research |
| **Context depth** | Tune `max_context_turns` per consultant | Shorter context for fast/cheap models, deeper for capable ones |
| **Temperature** | Tune `temperature` per consultant for determinism vs. creativity | Set 0.0 for strict reviewers, 0.3 for creative ones |
| **Runtime overrides** | API request body overrides workflow defaults | Override `max_rounds` or disable a specific consultant per request |

### 6.3 Adding a New Provider

To add a new model provider (e.g., Mistral, Cohere), implement one async function and register it:

```python
# In src/orchestrator/services/consultant_mcp.py

async def _call_mistral(
    config: ConsultantMcpConfig, messages: list[dict], tools: list | None = None,
) -> ProviderResponse:
    from mistralai import Mistral

    client = Mistral(api_key=config.api_key)
    kwargs: dict[str, Any] = {
        "model": config.model,
        "messages": messages,
        "temperature": config.temperature,
    }
    if tools:
        kwargs["tools"] = [t.to_mistral_schema() for t in tools]
    response = await client.chat.complete_async(**kwargs)
    return ProviderResponse.from_mistral(response)

_PROVIDER_REGISTRY["mistral"] = _call_mistral
```

Then reference it in the workflow YAML:

```yaml
  - name: mistral-reviewer
    provider: mistral
    model: mistral-large-latest
    persona: balanced_risk_reviewer
    temperature: 0.1
    tools: [search_documents, recall_prior_feedback]
    max_context_turns: 20
```

No changes to the orchestrator logic, no MCP server updates. The new `ConsultantMcp` instance automatically gets its own context, tools, and MCP server — identical capabilities to every other consultant.

## 7. Module Layout

Following the project's module conventions (`AGENTS.md`):

```text
src/orchestrator/
  __init__.py
  router.py                    # POST /analyze endpoint
  dependencies.py              # SDK client factory, settings injection
  exceptions.py                # OrchestratorError hierarchy
  schemas/
    __init__.py
    request.py                 # AnalyzeRequest, WorkflowOverride
    response.py                # AnalyzeResponse, ConsensusMetadata, ConsultantFeedback
    workflow.py                # WorkflowDefinition, ConsultantSpec, ConsensusConfig
  services/
    __init__.py
    orchestrator.py            # Main orchestration — query() with consensus loop
    workflow_loader.py         # Load/validate/merge workflow YAML + overrides
    consultant_mcp.py          # ConsultantMcp component, provider registry, agent loop
    consultant_tools.py        # Built-in tools available to ConsultantMcp agents
    provider_adapters.py       # ProviderResponse normalisation across SDKs
    prompt_renderer.py         # Render persona + master prompt + doc context
    consensus.py               # Consensus detection and convergence logic
    hooks.py                   # Audit, cost tracking, progress notification hooks
  models/
    __init__.py
    enums.py                   # Provider, ConvergenceRule, etc.
  workflows/
    tris_tender.yaml           # Default TRIS workflow
    multi_opinion.yaml         # Generic multi-opinion workflow template
```

## 8. Dependencies

New packages required:

| Package | Purpose | Notes |
|---|---|---|
| `claude-agent-sdk` | Main orchestrator engine | Core dependency |
| `anthropic` | Claude consultant direct API calls | Used by `ConsultantMcp` for `provider: claude` |
| `openai` | OpenAI consultant direct API calls | Used by `ConsultantMcp` for `provider: openai` |
| `google-genai` | Gemini consultant direct API calls | Already in project (`>=1.70.0`) |
| `pyyaml` | Workflow YAML parsing | Lightweight config loader |

Existing `google-genai` is already used by the extractor module. The `anthropic` package is likely already pulled in by `claude-agent-sdk`. Only `openai` is a net-new dependency for the consultant layer.

## 9. Configuration (src/config.py additions)

```python
# Orchestrator settings
anthropic_api_key: str = ""                      # ANTHROPIC_API_KEY (for Claude Agent SDK + Claude consultants)
openai_api_key: str = ""                         # OPENAI_API_KEY (for OpenAI consultants)
orchestrator_default_model: str = "opus"          # Main orchestrator model
orchestrator_max_turns: int = 80
orchestrator_max_budget_usd: float = 10.0
orchestrator_max_consensus_rounds: int = 3
orchestrator_workflow_dir: str = "src/orchestrator/workflows"
```

All three API keys (`ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `GEMINI_API_KEY`) are set as environment variables and read by `src/config.py`. Each `ConsultantMcp` receives the appropriate key based on the `provider` field in the workflow YAML. Model names, tools, and context depth are configured per consultant in the workflow YAML, not in global settings — this allows different workflows to use different models and tool configurations without config collisions.

## 10. API Surface

### POST /analyze

```json
{
  "workflow": "tris_tender",
  "files": ["<multipart file uploads>"],
  "overrides": {
    "consensus": {
      "max_rounds": 2,
      "consultants": {
        "openai-reviewer": { "model": "gpt-4o-mini" }
      }
    }
  }
}
```

### Response

```json
{
  "request_id": "uuid",
  "workflow": "tris_tender",
  "status": "completed",
  "assessment": "... final TRIS markdown report ...",
  "consensus": {
    "rounds_completed": 2,
    "converged": true,
    "consultants_used": [
      { "name": "claude-reviewer", "provider": "claude", "model": "sonnet" },
      { "name": "openai-reviewer", "provider": "openai", "model": "gpt-4o-mini" },
      { "name": "gemini-reviewer", "provider": "gemini", "model": "gemini-2.5-pro" }
    ],
    "high_confidence_items": ["Risk #1", "Risk #3", "Risk #5"],
    "disputed_items": [
      {
        "item": "Risk #7",
        "main_severity": "RED",
        "consultant_opinions": {
          "claude-reviewer": "RED",
          "openai-reviewer": "AMBER",
          "gemini-reviewer": "RED"
        },
        "final_severity": "RED",
        "note": "OpenAI rated AMBER; overridden by majority RED consensus"
      }
    ],
    "consultant_additions": ["Risk #24 (added by gemini-reviewer in round 2)"]
  },
  "cost": {
    "total_usd": 4.32,
    "breakdown": {
      "orchestrator": 2.10,
      "claude-reviewer": 0.85,
      "openai-reviewer": 0.72,
      "gemini-reviewer": 0.65
    }
  },
  "duration_ms": 145000
}
```

## 11. Document Extraction Integration

After the user uploads tender documents, the orchestrator uses the **existing extractor module** (`src/extractor/`) to convert every uploaded file into normalised text before any AI assessment begins. This is a direct Python service call — not an HTTP round-trip — so there is no network overhead between the orchestrator and the extractor.

> **Reference:** The full extraction pipeline design — stages, retry policy, chunking rules, Pydantic contracts — is documented in [`document-extractor-workflow.md`](../document-extractor/document-extractor-workflow.md).

### 11.1 Why Extract First?

The Main AI Agent (Claude) needs clean, machine-readable text. Tender packs arrive as a mix of PDFs, Word documents, scanned images, spreadsheets, and plain-text files. The extractor handles format normalisation, Office-to-PDF conversion, OCR-equivalent processing (via Gemini vision), chunking of oversized documents, and retry/error recovery — all concerns the orchestrator should not own.

### 11.2 Integration Point

The orchestrator calls `extract_batch` directly from the extractor's service layer:

```python
from src.extractor.services.extraction import extract_batch
from src.extractor.services.intake import receive_files
from src.extractor.schemas.options import ExtractOptions, ExtractMode, OutputFormat
from src.extractor.dependencies import get_gemini_client
from src.config import get_settings

# 1. Receive uploads — creates a request_id and FileInfo per file.
request_id, file_infos = await receive_files(uploaded_files)

# 2. Configure extraction for tender analysis.
extract_options = ExtractOptions(
    mode=ExtractMode.FULL_TEXT,      # extract the complete document text
    format=OutputFormat.MARKDOWN,    # markdown preserves headings/structure
    max_retries=2,
    allow_chunking=True,             # large documents are chunked automatically
)

# 3. Run the full extraction pipeline for every file concurrently.
settings = get_settings()
gemini_client = get_gemini_client()
success_count, error_count, results = await extract_batch(
    file_infos, extract_options, settings, gemini_client,
)
```

Key design choices:

| Choice | Rationale |
|---|---|
| **`full-text` mode** | The orchestrator needs the entire document content, not a summary. The Main AI and consultants perform their own analysis — they need the raw material. |
| **`markdown` format** | Preserves headings, lists, and table structure from the original documents. This gives the AI models structural cues (section titles, numbered clauses) that improve assessment accuracy. |
| **Direct service call** | Avoids serialising/deserialising files over HTTP. The orchestrator and extractor share the same process, so calling `extract_batch` is a regular async function call. |
| **Chunking enabled** | Tender packs can contain 100+ page documents. The extractor's `complexity_guard` automatically chunks oversized files and merges chunk outputs, so the orchestrator always receives a single coherent text per document. |

### 11.3 Assembling the Documents Summary

After extraction, the orchestrator assembles all successful results into a single `documents_summary` string that is passed to the Main AI Agent's prompt and to each `ConsultantMcp.review()` call.

```python
def assemble_documents_summary(
    results: list[DocumentResult],
) -> str:
    """Build a combined markdown document from extraction results.

    Each document's extracted text is wrapped in a labelled section so
    the AI can reference individual files by name.
    """
    sections: list[str] = []
    for r in results:
        if r.status != "success" or r.output_text is None:
            continue
        sections.append(
            f"---\n"
            f"## Document: {r.filename}\n"
            f"*(source: {r.source_kind}, pages/chunks: {r.chunk_count})*\n\n"
            f"{r.output_text}"
        )
    return "\n\n".join(sections)
```

The resulting `documents_summary` is a single markdown string where each uploaded document occupies a clearly-labelled `## Document: <filename>` section. This lets the Main AI and consultants:

- Reference specific documents by name in the assessment.
- Distinguish content from different tender pack files.
- Trace findings back to their source document.

### 11.4 Handling Extraction Errors

The extractor never throws — every file returns a `DocumentResult` with either `status="success"` or `status="error"`. The orchestrator handles errors per-document:

| Scenario | Orchestrator behaviour |
|---|---|
| **All documents extracted successfully** | Proceed normally. Build `documents_summary` from all results. |
| **Some documents failed** | Include successful documents in the `documents_summary`. Append a `## Extraction Failures` section listing the failed filenames and their error codes/messages. The Main AI is instructed to acknowledge gaps in its assessment when source documents are missing. The final `AnalyzeResponse` includes the per-document extraction status. |
| **All documents failed** | Abort the analysis. Return an error response immediately without invoking the AI agents. No cost is incurred for the assessment. |

Failed documents are surfaced in the response:

```python
extraction_failures = [
    {"filename": r.filename, "error_code": r.error_code, "error_message": r.error_message}
    for r in results
    if r.status == "error"
]
```

### 11.5 Context Window Management

Tender packs can produce very large combined text. Before passing the `documents_summary` to the orchestrator and consultants, a context budget check runs:

| Consumer | Context strategy |
|---|---|
| **Main AI (Claude Opus/Sonnet via Agent SDK)** | Claude supports 200k tokens. The full `documents_summary` is passed in the user prompt. If it exceeds a configurable threshold (default: 150k tokens estimated), the orchestrator re-extracts with `mode=summary` for the largest documents to reduce volume while preserving key content. |
| **ConsultantMcp (all providers)** | Each consultant receives the `documents_summary` text in its first round via `ConsultantMcp.review()`. Because each `ConsultantMcp` maintains its own context, subsequent rounds reference prior messages instead of re-sending full documents. If the text exceeds the target model's context limit, the orchestrator passes per-document summaries (extracted in `summary` mode) instead of full text. The `consultant_token_limit` in the workflow YAML controls this threshold per consultant. |

This strategy ensures every consumer gets the richest context its model supports, without exceeding provider limits.

### 11.6 Extraction Configuration in Workflow YAML

The extraction step is configurable per workflow:

```yaml
# workflows/tris_tender.yaml (additions)

extraction:
  mode: full-text                      # default for tender analysis
  format: markdown
  max_retries: 2
  allow_chunking: true
  chunking:
    enabled: true
    unit: auto                         # extractor chooses page/section/character
    target_size: 10
    max_chunks: 20
    merge_strategy: concat_markdown
  context_budget:
    main_agent_token_limit: 150000     # switch to summary mode above this
    consultant_token_limit: 80000      # per-consultant context cap
    fallback_mode: summary             # mode used when full-text exceeds budget
```

## 12. Data Flow (End-to-End)

```
1. User uploads tender documents via POST /analyze
                    │
2. Router validates request, loads workflow YAML
                    │
3. Document extraction (Section 11):
   │
   ├─ receive_files() — assigns request_id + FileInfo per upload
   │
   ├─ extract_batch() — full extraction pipeline per document:
   │   ├─ validate → route → convert (if Office) → prepare
   │   ├─ complexity_guard → chunk if needed
   │   ├─ call_gemini per chunk → merge chunks
   │   └─ process_output → DocumentResult (success or captured error)
   │
   ├─ assemble_documents_summary() — merge all successful extractions
   │   into a single labelled markdown string
   │
   └─ context budget check — downgrade to summary mode if text
      exceeds provider context limits
                    │
4. ConsultantMcp instances built from workflow YAML:
   ├─ ConsultantMcp(provider="claude",  model=..., tools=[...])
   ├─ ConsultantMcp(provider="openai",  model=..., tools=[...])
   └─ ConsultantMcp(provider="gemini",  model=..., tools=[...])
   Each registered as an independent MCP server
                    │
5. Prompt renderer builds:
   - System prompt (TRIS persona)
   - User prompt (master prompt + documents_summary)
                    │
6. Orchestrator calls Claude Agent SDK query():
   │
   ├─ Claude (main) generates V1 assessment
   │
   ├─ Claude (main) calls consultant MCP servers:
   │   ├─ claude-reviewer.review(V1, docs, round=1)  → agent loop → Anthropic API
   │   ├─ openai-reviewer.review(V1, docs, round=1)  → agent loop → OpenAI API
   │   └─ gemini-reviewer.review(V1, docs, round=1)  → agent loop → Gemini API
   │   Each consultant uses tools internally, stores context
   │
   ├─ Claude (main) reads feedback, decides to revise
   │
   ├─ Claude (main) generates V2 assessment
   │
   ├─ Claude (main) re-consults (round=2) → consultants remember round 1
   │   → all return CONSENSUS
   │
   └─ Claude (main) produces final assessment + consensus metadata
                    │
7. Router assembles AnalyzeResponse and returns to user
```

## 13. Risks & Open Questions

### Risks

| Risk | Severity | Mitigation |
|---|---|---|
| Context window limits | HIGH | Extracted text may exceed context limits for some provider/model combinations. Use `consultant_token_limit` to auto-switch to summary mode per consultant. |
| Cost escalation | HIGH | Multiple rounds × multiple providers compounds cost. Enforce `max_budget_usd` and `max_consensus_rounds`. |
| Latency | MEDIUM | Sequential consensus rounds add latency. Consult all providers in parallel within each round (the SDK supports parallel tool calls). |
| Provider API downtime | MEDIUM | One consultant failing shouldn't block the whole analysis. Implement fallback/skip logic in hooks. |
| Inconsistent feedback format | MEDIUM | Different providers may not follow the structured feedback template perfectly. Each `ConsultantMcp` includes a `parse_consultant_feedback()` step that validates and normalises responses. |
| Claude Agent SDK maturity | LOW | SDK is relatively new. Pin version, test thoroughly, watch changelog. |

### Open Questions

- [ ] Should the consensus loop be driven by the orchestrator's reasoning (prompt-driven) or by external Python control flow (code-driven)? Prompt-driven is more flexible but harder to guarantee convergence. Code-driven is deterministic but less adaptive.
- [ ] How to handle documents that exceed the context window of certain models (especially OpenAI's smaller context)? The `consultant_token_limit` config auto-downgrades to summary mode, but should we also support chunked multi-turn reviews for large document sets?
- [ ] Should consultants have access to previous rounds' feedback from other consultants, or only see the latest assessment? Cross-pollination might help convergence but could cause groupthink.
- [ ] What is the optimal `max_context_turns` per provider? Larger context improves cross-round reasoning but increases cost and latency. Should cheaper models get shorter context?
- [ ] Streaming: should the API stream partial results (assessment-in-progress, consultant feedback arriving) or only return the final result? Streaming improves UX for long-running analyses.
- [ ] What is the practical cost per analysis? Need benchmarks with real tender packs across all three providers.

## 14. Relationship to Existing Codebase

| Existing Component | Relationship |
|---|---|
| `src/extractor/` | Called via `extract_batch()` / `receive_files()` to normalise uploaded tender documents into markdown text before AI assessment (see Section 11) |
| `docs/draft/3-concept/document-extractor/document-extractor-workflow.md` | Design doc for the extraction pipeline — defines stages, retry policy, chunking rules, and Pydantic contracts that the orchestrator depends on |
| `src/config.py` | Extended with orchestrator and provider API key settings |
| `src/common/exceptions.py` | Base for `OrchestratorError` hierarchy |
| `src/common/error_handlers.py` | Handles orchestrator errors in the standard envelope |
| `src/main.py` | Registers the orchestrator router at `/analyze` |
| `docs/draft/1-references/CLAUDE 1.md` | TRIS persona used as the orchestrator's system prompt |
| `docs/draft/1-references/new-master-prompt.md` | TRIS master prompt used in the orchestrator's user prompt |

## 15. Future Extensions

- **More providers:** Register Mistral, Cohere, or local models (Ollama) in `_PROVIDER_REGISTRY` — one async function per provider, zero orchestrator changes. Each new provider automatically gets full `ConsultantMcp` capabilities (own context, tools, agent loop).
- **Specialized consultant tools:** Add domain-specific tools to individual `ConsultantMcp` agents — e.g., a `lookup_regulation` tool for a legal-focused consultant, or a `query_pricing_db` tool for a commercial reviewer.
- **Persistent consultant memory:** Extend `ConversationContext` to persist across analysis runs, so a consultant can reference patterns from previous tender packs.
- **Specialized consultants:** A "legal-only" consultant that focuses exclusively on contractual clauses (Section 4+5 of TRIS).
- **Feedback memory:** Store consultant feedback across runs to build a knowledge base of common tender patterns.
- **Interactive mode:** Support live TRM sessions where the user asks follow-up questions and the orchestrator + consultants respond in real-time (leveraging `ClaudeSDKClient` for session continuity).
- **Configurable output templates:** Beyond TRIS — support proposal reviews, contract comparisons, compliance checks using different master prompts.
