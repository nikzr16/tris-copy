# TRIS — Complete Handover Document

> **Audience:** Developers with limited Python / GenAI experience.
> **Last updated:** 2026-04-16
> **Purpose:** After reading this document front-to-back you should understand *every single thing* TRIS does, how it does it, and where every piece of code lives.

---

## Table of Contents

1. [What is TRIS?](#1-what-is-tris)
2. [High-Level Architecture](#2-high-level-architecture)
3. [Technology Stack & Dependencies](#3-technology-stack--dependencies)
4. [How to Run the Project](#4-how-to-run-the-project)
5. [Configuration & Environment Variables](#5-configuration--environment-variables)
6. [The Two API Endpoints (Bird's Eye View)](#6-the-two-api-endpoints-birds-eye-view)
7. [FLOW 1 — Document Extraction (`POST /extract`)](#7-flow-1--document-extraction-post-extract)
   - 7.1 [End-to-End Flow Diagram](#71-end-to-end-flow-diagram)
   - 7.2 [Step-by-Step Walkthrough](#72-step-by-step-walkthrough)
   - 7.3 [Prompts Used in Extraction](#73-prompts-used-in-extraction)
   - 7.4 [Code-to-Flow Mapping](#74-code-to-flow-mapping)
8. [FLOW 2 — Tender Analysis (`POST /analyze`)](#8-flow-2--tender-analysis-post-analyze)
   - 8.1 [End-to-End Flow Diagram](#81-end-to-end-flow-diagram)
   - 8.2 [Step-by-Step Walkthrough](#82-step-by-step-walkthrough)
   - 8.3 [All Prompts Used in Analysis](#83-all-prompts-used-in-analysis)
   - 8.4 [Code-to-Flow Mapping](#84-code-to-flow-mapping)
9. [Folder Structure Reference](#9-folder-structure-reference)
10. [Data Models & Schemas (Every Single One)](#10-data-models--schemas-every-single-one)
11. [Error Handling](#11-error-handling)
12. [Glossary](#12-glossary)

---

## 1. What is TRIS?

**TRIS (Tender Risk & Intelligence Scan)** is a backend API that does two things:

1. **Extracts** — Upload any document (PDF, Word, image, etc.) and TRIS uses Google's Gemini AI to pull out the text, metadata, tables, or a summary.
2. **Analyzes** — Upload tender documents and TRIS runs a multi-AI-agent pipeline to produce a comprehensive risk analysis report. Think of it as having three AI analysts (Claude, Gemini, GPT) working together to tear apart a tender and find every risk, contradiction, and hidden obligation.

TRIS is a **FastAPI** web server. You send it HTTP requests (files + options), and it sends back JSON responses (the extracted data or the analysis report).

---

## 2. High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        TRIS FastAPI Server                       │
│                            (src/main.py)                         │
│                                                                  │
│  ┌─────────────────────┐      ┌──────────────────────────────┐  │
│  │  POST /extract       │      │  POST /analyze                │  │
│  │  (Extractor Module)  │      │  (Analyzer Module)            │  │
│  │                      │      │                               │  │
│  │  Uses: Gemini only   │      │  Uses: Claude (boss)          │  │
│  │                      │      │         Gemini (sub-agent)     │  │
│  │  Purpose:            │      │         GPT (sub-agent)        │  │
│  │  Pull text/data out  │      │                               │  │
│  │  of documents        │      │  Purpose:                     │  │
│  │                      │      │  Multi-agent tender risk       │  │
│  │                      │      │  analysis                     │  │
│  └─────────────────────┘      └──────────────────────────────┘  │
│                                                                  │
│  ┌─────────────────────────────────────────────────────────────┐ │
│  │  Common Layer (src/common/)                                  │ │
│  │  - Error handling, concurrency utilities, shared exceptions  │ │
│  └─────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
         │               │               │
         ▼               ▼               ▼
   ┌──────────┐   ┌──────────┐   ┌──────────┐
   │  Gemini   │   │  Claude   │   │   GPT    │
   │  API      │   │  API      │   │   API    │
   │ (Google)  │   │(Anthropic)│   │ (OpenAI) │
   └──────────┘   └──────────┘   └──────────┘
```

### Key Design Principle

The analyzer uses a **boss-worker pattern**:
- **Claude** is the "boss" — it creates work, reviews results, and writes the final report.
- **Gemini** and **GPT** are the "workers" — they execute individual analysis tasks assigned by Claude.

---

## 3. Technology Stack & Dependencies

| Technology | What it does | Where it's used |
|---|---|---|
| **Python 3.11+** | Programming language | Everything |
| **FastAPI** | Web framework that handles HTTP requests | `src/main.py`, all `router.py` files |
| **Uvicorn** | Web server that runs FastAPI | Started via command line |
| **Pydantic** | Data validation — makes sure data has the right shape | All `schemas/` folders |
| **pydantic-settings** | Reads config from `.env` file | `src/config.py` |
| **google-genai** | Google's Gemini AI SDK | Extractor + Analyzer |
| **anthropic** | Anthropic's Claude AI SDK | Analyzer only |
| **openai** | OpenAI's GPT SDK | Analyzer only |
| **pymupdf** | Reads PDF files (extracts text, checks encryption) | Extractor only (validation + chunking) |
| **mcp** | Model Context Protocol (agent tool framework) | `agents/gemini_agent.py`, `agents/gpt_agent.py` (standalone mode) |
| **uv** | Python package manager (like npm for Python) | Install & run commands |

### Install command
```bash
uv sync          # Installs all dependencies
```

---

## 4. How to Run the Project

```bash
# 1. Clone the repo and enter it
cd tris

# 2. Install dependencies
uv sync

# 3. Copy .env.example to .env and fill in your API keys
cp .env.example .env
# Edit .env: set GEMINI_API_KEY, ANTHROPIC_API_KEY, OPENAI_API_KEY

# 4. Start the server
uv run uvicorn src.main:app --host 127.0.0.1 --port 8000 --reload

# 5. Verify it's running
curl http://127.0.0.1:8000/health
# → {"status":"ok","app":"tris"}
```

The API docs are auto-generated at: `http://127.0.0.1:8000/docs`

---

## 5. Configuration & Environment Variables

All configuration lives in **`src/config.py`** as a `Settings` class. Values are read from a `.env` file.

| Variable | Default | What it controls |
|---|---|---|
| `APP_NAME` | `tris` | Name shown in /health |
| `DEBUG` | `false` | Enables debug mode |
| `GEMINI_API_KEY` | *(required)* | API key for Google Gemini |
| `GEMINI_MODEL` | `gemini-3.1-pro-preview` | Which Gemini model to call |
| `GEMINI_TEMPERATURE` | `0.0` | How creative/random Gemini's output is (0 = deterministic) |
| `GEMINI_REQUEST_TIMEOUT_SECONDS` | `30` | How long to wait for Gemini in the extractor |
| `EXTRACT_BATCH_CONCURRENCY` | `3` | Max files processed simultaneously |
| `EXTRACT_CHUNK_CONCURRENCY` | `2` | Max chunks of one file processed simultaneously |
| `MAX_UPLOAD_SIZE_MB` | `50` | File size limit |
| `LIBREOFFICE_PATH` | `libreoffice` | Path to LibreOffice binary (for Word→PDF conversion) |
| `ANTHROPIC_API_KEY` | *(required for /analyze)* | API key for Claude |
| `CLAUDE_MODEL` | `claude-opus-4-6-20260217` | Which Claude model to call |
| `CLAUDE_TEMPERATURE` | `0.0` | Creativity for Claude |
| `CLAUDE_MAX_TOKENS` | `32768` | Max output length for Claude |
| `OPENAI_API_KEY` | *(required for /analyze)* | API key for GPT |
| `GPT_MODEL` | `gpt-5.4` | Which GPT model to call |
| `GPT_TEMPERATURE` | `0.0` | Creativity for GPT |
| `GPT_MAX_TOKENS` | `128000` | Max output length for GPT |
| `ANALYZE_MAX_REVIEW_ITERATIONS` | `3` | Max times Claude can ask sub-agents to redo work |
| `ANALYZE_PARSE_MODEL` | `gemini` | Which AI parses documents in the analyzer |
| `ANALYZE_PARSE_GEMINI_MODEL` | `gemini-3.1-flash-lite-preview` | Lite Gemini model used **only** for text extraction inside `/analyze` (cheaper, faster than the main model) |
| `ANALYZE_AGENT_CONCURRENCY` | `4` | Max sub-agents running simultaneously |
| `ANALYZE_GEMINI_TIMEOUT_SECONDS` | `600` | Gemini timeout for analysis (10 minutes — analysis is heavy) |
| `ANALYZE_OUTPUT_DIR` | `output` | Where the final markdown report is saved |

**How it works in code:** The `get_settings()` function creates one `Settings` object and caches it forever (`@lru_cache`). Every part of the app gets the same object.

---

## 6. The Two API Endpoints (Bird's Eye View)

### `POST /extract` — Document Extraction
- **Input:** Upload file(s) + optional JSON options
- **Output:** Extracted text/data from each file
- **AI Used:** Gemini only
- **Use case:** "I have a PDF, give me its text content"

### `POST /analyze` — Tender Risk Analysis
- **Input:** Upload tender document(s) + optional JSON options
- **Output:** A structured risk analysis report with sections, risk ratings, and action items
- **AI Used:** Claude (boss) + Gemini (worker) + GPT (worker)
- **Use case:** "I have 3 tender documents, analyze all risks"

---

## 7. FLOW 1 — Document Extraction (`POST /extract`)

### 7.1 End-to-End Flow Diagram

```
User uploads file(s) + options
         │
         ▼
┌─────────────────────┐
│  1. INTAKE            │  Read bytes, assign UUID, detect file type
│     (intake.py)       │
└─────────┬─────────────┘
         │
         ▼
┌─────────────────────┐
│  2. VALIDATION       │  Check: empty? supported type? encrypted?
│     (validation.py)  │
└─────────┬─────────────┘
         │
         ▼
┌─────────────────────┐
│  3. ROUTING          │  Classify: native-pdf / native-text / native-image / office
│     (routing.py)     │
└─────────┬─────────────┘
         │
    ┌─────┴─────┐
    │           │
    ▼           ▼
┌────────┐  ┌──────────────┐
│ Native │  │ Office file  │  Convert Word/Excel/PPT → PDF via LibreOffice
│ file   │  │ (conversion) │
└────┬───┘  └──────┬───────┘
    │              │
    ▼              ▼
┌─────────────────────┐
│  4. PREPARATION      │  Wrap into NormalizedInput (uniform format for AI)
│     (preparation.py) │
└─────────┬─────────────┘
         │
         ▼
┌─────────────────────┐
│  5. CHUNKING         │  If file is too big: split into pieces
│     (chunking.py)    │  Strategies: by page, by section, by character count
└─────────┬─────────────┘
         │
         ▼
┌─────────────────────┐
│  6. GEMINI AI CALL   │  Send each chunk + prompt to Gemini
│     (gemini.py)      │  With retry logic (up to 3 retries)
└─────────┬─────────────┘
         │
         ▼
┌─────────────────────┐
│  7. OUTPUT           │  Format & validate the AI response
│     (output.py)      │  Merge chunks if needed
└─────────┬─────────────┘
         │
         ▼
  JSON response returned to user
```

### 7.2 Step-by-Step Walkthrough

#### Step 1: Intake (`src/extractor/services/intake.py`)

**What happens:** When files are uploaded, this service reads each file's raw bytes and assigns it a unique ID.

**Code flow:**
1. Generate a `request_id` (UUID) for this entire upload batch
2. For each uploaded file:
   - Generate a `document_id` (UUID) for this specific file
   - Read all the bytes from the upload
   - Detect the filename, extension (`.pdf`, `.docx`, etc.), and MIME type
   - Package it all into a `FileInfo` object

**Data structure created:**
```python
FileInfo(
    document_id="abc-123",
    filename="tender.pdf",
    media_type="application/pdf",
    extension=".pdf",
    content_bytes=b"...raw file bytes..."
)
```

#### Step 2: Validation (`src/extractor/services/validation.py`)

**What happens:** Three checks run on every file before any processing:

1. **Empty check** — Is the file 0 bytes? If yes → error.
2. **Supported type check** — Is the file extension in our allowed list? Supported:
   - PDF: `.pdf`
   - Text: `.txt`, `.md`, `.csv`, `.tsv`, `.json`, `.xml`, `.html`
   - Images: `.png`, `.jpg`, `.jpeg`, `.tiff`, `.bmp`, `.webp`
   - Office: `.docx`, `.doc`, `.xlsx`, `.xls`, `.pptx`, `.ppt`, `.odt`, `.ods`, `.odp`, `.rtf`
3. **Encryption check** — Is the PDF or Office file password-protected?
   - For PDFs: Opens with `pymupdf` and checks `doc.is_encrypted`
   - For Office files: Checks for OLE encryption marker bytes in the file header

If any check fails, an error is returned immediately for that file.

#### Step 3: Routing (`src/extractor/services/routing.py`)

**What happens:** Classifies the file into one of four categories based on its extension:

| Extension | Category | Source Kind |
|---|---|---|
| `.pdf` | `native-pdf` | `pdf` |
| `.txt`, `.md`, `.csv`, etc. | `native-text` | `text` |
| `.png`, `.jpg`, etc. | `native-image` | `image` |
| `.docx`, `.xlsx`, `.pptx`, etc. | `office` | `office` |

This classification determines how the file will be processed next.

#### Step 4: Conversion (`src/extractor/services/conversion.py`) — Office files only

**What happens:** If the file is an Office document (Word, Excel, PowerPoint, etc.), it needs to be converted to PDF first because Gemini can read PDFs but not `.docx` files directly.

**How it works:**
1. Write the file bytes to a temporary directory
2. Call LibreOffice in headless (no GUI) mode: `libreoffice --headless --convert-to pdf`
3. Read the resulting PDF bytes
4. Return a `NormalizedInput` with `source_kind=pdf`

If LibreOffice isn't installed or the conversion fails → error asking the user to manually export to PDF.

#### Step 5: Preparation (`src/extractor/services/preparation.py`) — Native files only

**What happens:** For files that don't need conversion (PDF, text, images), this simply wraps the raw bytes into a `NormalizedInput` — the standard format that the rest of the pipeline expects.

```python
NormalizedInput(
    content=b"...file bytes...",
    source_kind="pdf",        # or "text", "image"
    media_type="application/pdf",
    original_filename="tender.pdf"
)
```

#### Step 6: Chunking (`src/extractor/services/chunking.py`)

**What happens:** If the file exceeds the max upload size (default 50 MB), it gets split into smaller pieces. If the file is small enough → no splitting, just continue.

**Chunking strategies:**
1. **By page** (for PDFs) — Splits the PDF into groups of N pages (default 10)
2. **By section** (for text) — Splits at heading boundaries or double-newlines
3. **By character count** — Splits at character boundaries as a fallback

Each chunk becomes its own `NormalizedInput` and will be sent to Gemini separately.

After all chunks are processed, their outputs are **merged** using one of these strategies:
- `concat_text` — Just join with newlines
- `concat_markdown` — Join with markdown horizontal rules (`---`)
- `json_object` — Merge JSON objects
- `json_array` — Concatenate JSON arrays

#### Step 7: Gemini AI Call (`src/extractor/services/gemini.py`)

**What happens:** This is where the AI magic happens. Each chunk is sent to Google Gemini with a specific prompt based on the extraction mode.

**The call flow:**
1. Build a prompt (see [Section 7.3](#73-prompts-used-in-extraction) for all prompts)
2. Package the file content:
   - Text files → sent as plain text in the prompt
   - PDFs/images → sent as binary data using `Part.from_bytes()`
3. Call `client.models.generate_content()` with temperature 0 (deterministic)
4. If it fails → retry with exponential backoff (wait 1s, 2s, 4s...)
5. Maximum of 2 retries by default

**Retry logic details:**
- Retryable errors: HTTP 408, 429, 500, 502, 503, 504, timeout, connection errors
- Timeout errors only get 1 retry
- Backoff formula: `min(2^attempt, 8) + random(0, 0.5)` seconds

#### Step 8: Output Processing (`src/extractor/services/output.py`)

**What happens:** Takes Gemini's raw text response and formats/validates it based on the extraction mode.

| Mode | What it does | Returns |
|---|---|---|
| `full-text` | Returns extracted text (optionally strips markdown) | `output_text` |
| `summary` | Returns the summary (optionally strips markdown) | `output_text` |
| `structured` | Parses JSON and validates against user's schema | `output_json` |
| `metadata` | Parses JSON, ensures it's a JSON object | `output_json` |
| `table` | Parses JSON, ensures it's an array of `{headers, rows}` | `output_json` |

The JSON extraction is smart — it strips markdown code fences (` ```json ... ``` `) that Gemini often wraps responses in.

### 7.3 Prompts Used in Extraction

There are **5 extraction mode prompts** + 1 visual content instruction. Here is every single prompt used:

#### Visual Content Instruction (appended to non-text modes)
```
For any images, photographs, charts, graphs, diagrams, figures, or other visual
elements, include a concise inline description in square brackets (for example:
[Image: Bar chart of quarterly revenue with Q3 highest]). Do not skip visual content.
```

#### Mode: `full-text`
```
Extract the full text content from this document. Preserve headings, sections,
and readable structure. Reproduce every word, character, and number exactly as
it appears. Do not paraphrase, abbreviate, or omit any content. When visual
elements carry meaning, include their descriptions inline. Return the result
in Markdown format.
```

#### Mode: `summary`
```
Produce a concise summary of this document. Capture the main points and key
information. Include key visual findings when they affect the document meaning.
Return the result in Markdown format.
```

#### Mode: `structured`
```
Extract structured data from this document according to the provided JSON schema.
Transcribe field values character-for-character from the source. Do not infer,
abbreviate, or rephrase values. Include relevant visual details in schema fields
when applicable. Return ONLY valid JSON matching the schema.
```
*(Plus the user's JSON schema appended below)*

#### Mode: `metadata`
```
Extract metadata from this document including title, author, dates, document type,
language, and any other available metadata fields. Copy values exactly as they
appear in the document. If inferable, include visual-signal metadata such as
has_images, has_charts, or figure_count. Return ONLY valid JSON with these fields.
```

#### Mode: `table`
```
Extract all visible tables from this document, including image-based or scanned
tables when present. Transcribe every cell value exactly as written. Do not round
numbers, abbreviate text, or drop characters. Return ONLY a valid JSON array where
each element represents a table. Each table should have 'headers' (list of column
names) and 'rows' (list of row arrays).
```

#### Converted Office Note (prepended when file was Word/Excel/PPT)
```
Note: This PDF was converted from a Microsoft Office or OpenDocument file.
Interpret it as an office document artifact.
```

#### Retry Validation Error Feedback (appended on last retry if previous output was invalid)
```
IMPORTANT: The previous attempt produced invalid output. Error: {error_message}
Please correct the output to fix this error.
```

#### How the prompt is assembled (in `_build_prompt()`)
```
1. [If Office conversion] → Add "Note: This PDF was converted..."
2. [Mode prompt] → Add the mode-specific prompt from above
3. [If not plain text] → Add visual content instruction
4. [If structured mode + schema provided] → Add "Required JSON schema: ..."
5. [If validation error on retry] → Add "IMPORTANT: The previous attempt..."
```

### 7.4 Code-to-Flow Mapping

| Flow Step | File | Key Function |
|---|---|---|
| API endpoint entry | `src/extractor/router.py` | `extract()` |
| Read uploaded files | `src/extractor/services/intake.py` | `receive_files()` |
| Validate files | `src/extractor/services/validation.py` | `validate_file()` |
| Classify file type | `src/extractor/services/routing.py` | `route_file()` |
| Convert Office→PDF | `src/extractor/services/conversion.py` | `convert_to_pdf()` |
| Wrap native files | `src/extractor/services/preparation.py` | `prepare_native()` |
| Size check + chunking | `src/extractor/services/chunking.py` | `complexity_guard()`, `chunk_input()` |
| Call Gemini AI | `src/extractor/services/gemini.py` | `call_gemini()`, `_send_request()` |
| Format/validate output | `src/extractor/services/output.py` | `process_output()` |
| Orchestrate per-file | `src/extractor/services/extraction.py` | `extract_document()` |
| Orchestrate the batch | `src/extractor/services/extraction.py` | `extract_batch()` |

---

## 8. FLOW 2 — Tender Analysis (`POST /analyze`)

This is the crown jewel of TRIS. It's a **multi-agent AI pipeline** with an iterative quality loop.

### 8.1 End-to-End Flow Diagram

```
User uploads tender document(s)
         │
         ▼
┌────────────────────────────────────────────────────────────────────┐
│  STAGE 1: PARSE                                                     │
│  Delegates FULLY to the shared extractor pipeline                   │
│  (validate → route → convert → chunk → Gemini full-text extract)   │
│  Model: gemini-3.1-flash-lite-preview  (fast lite model for extraction)     │
│  File: parser.py → extract_document()                               │
└─────────────────────────────┬──────────────────────────────────────┘
                              │
                              ▼
                    ┌─────────────────┐
                    │ DocumentContext  │  All documents merged into one big text blob
                    │ (combined_text)  │
                    └────────┬────────┘
                             │
                             ▼
┌────────────────────────────────────────────────────────────────────┐
│  STAGE 2: ASSESS (Claude is the boss)                               │
│  Claude reads ALL documents and creates a list of assessment         │
│  tasks (e.g., "analyze risk section", "check deadlines")            │
│  Each task gets assigned to either Gemini or GPT                    │
│  File: assessor.py                                                  │
└─────────────────────────────┬──────────────────────────────────────┘
                              │
                              ▼
                    ┌─────────────────┐
                    │ Assessment[]    │  e.g., [A1: "Project Metadata", A2: "Risk Register", ...]
                    └────────┬────────┘
                             │
                             ▼
┌────────────────────────────────────────────────────────────────────┐
│  STAGE 3: REVIEW LOOP (iterate up to N times)                       │
│                                                                     │
│  ┌──────────────────────────────────────────────────────────────┐   │
│  │  3a. DELEGATE — Send each assessment to its assigned agent    │   │
│  │      Gemini or GPT runs the analysis task                     │   │
│  │      File: registry.py                                        │   │
│  └──────────────────────────┬───────────────────────────────────┘   │
│                             │                                       │
│                             ▼                                       │
│  ┌──────────────────────────────────────────────────────────────┐   │
│  │  3b. REVIEW — Claude reads ALL sub-agent results and grades   │   │
│  │      each one: "satisfied" or "needs_revision"                │   │
│  │      If needs_revision → provides specific feedback            │   │
│  │      File: reviewer.py                                        │   │
│  └──────────────────────────┬───────────────────────────────────┘   │
│                             │                                       │
│                 ┌───────────┴───────────┐                           │
│                 │                       │                           │
│        All satisfied?             Some need revision?               │
│                 │                       │                           │
│            Exit loop            Go to 3a with feedback              │
│                                 (agent sees what to fix)            │
│                                                                     │
│  Max iterations: 3 (configurable)                                   │
└─────────────────────────────┬──────────────────────────────────────┘
                              │
                              ▼
┌────────────────────────────────────────────────────────────────────┐
│  STAGE 4: DOCUMENTIZE (Claude assembles the final report)           │
│  Takes all satisfied results and merges them into one cohesive      │
│  TRIS report with the exact section structure defined in the prompt │
│  File: documentizer.py                                              │
└─────────────────────────────┬──────────────────────────────────────┘
                              │
                              ▼
┌────────────────────────────────────────────────────────────────────┐
│  STAGE 5: SAVE & RESPOND                                            │
│  - Save markdown report to output/tender-analysis.md                │
│  - Return JSON response with the report + all assessment results    │
│  File: orchestrator.py                                              │
└────────────────────────────────────────────────────────────────────┘
```

### 8.2 Step-by-Step Walkthrough

#### Stage 1: Parse (`src/analyzer/services/parser.py`)

**What happens:** Every uploaded file is converted to plain text so the AI agents can read it.

**How it works:** `parser.py` is a thin wrapper — it calls `extract_document()` from the **shared extractor pipeline** (the exact same code that powers `POST /extract`). File validation, routing, Office-to-PDF conversion, chunking, and the Gemini call are all handled inside the extractor.

The only difference from a direct `/extract` call is the Gemini model: the analyzer uses `gemini-3.1-flash-lite-preview` (faster, cheaper) instead of the main `GEMINI_MODEL`. This is done by creating a temporary settings copy with the model overridden:

```python
parse_settings = settings.model_copy(
    update={"gemini_model": settings.analyze_parse_gemini_model}
)
result = await extract_document(
    file_info=file_info,
    options=ExtractOptions(mode=ExtractMode.FULL_TEXT, format=OutputFormat.MARKDOWN),
    settings=parse_settings,   # ← lite model
    client=get_gemini_client(),
)
```

**What file types work:** Everything the extractor supports — PDF, Word/Excel/PowerPoint (auto-converted to PDF via LibreOffice), images (Gemini reads them natively), and plain text files.

**After all files are parsed, they're merged:**
```python
# Each document gets a header
"### Document: tender.pdf\n\n{extracted text}"

# Documents are joined with "---" separators
combined_text = "\n\n---\n\n".join(all_documents)
```

The result is a `DocumentContext` containing:
- `combined_text` — All documents in one massive string
- `total_characters` — Character count
- `total_pages` — Chunk count (one per page group)
- `documents[]` — Individual `ParsedDocument` objects

> **Note:** The old parser used `pymupdf` to read PDFs directly and had its own Gemini OCR call for scanned files. That code has been removed. The extractor pipeline handles all of this internally.

#### Stage 2: Assess (`src/analyzer/services/assessor.py`)

**What happens:** Claude reads all the documents and creates a specific list of analysis tasks.

**The API call:**
```python
response = claude_client.messages.create(
    model="claude-opus-4-6-20260217",
    max_tokens=32768,
    temperature=0.0,
    system=<assessment system prompt> + <TRIS master prompt>,   # see Section 8.3
    messages=[{"role": "user", "content": <user message>}],
    timeout=None,  # no timeout — this call can take minutes
)
```

**The user message sent to Claude:**
```
Analyze the following tender documents and produce a JSON assessment list
following the schema in your instructions.

### Document: doc1.pdf
{full text of doc1}

---

### Document: doc2.pdf
{full text of doc2}
```

**What Claude returns:** A JSON array of assessment tasks, like:
```json
[
  {
    "id": "A1",
    "title": "Project Metadata & Silent Disqualifiers",
    "instructions": "Extract all project metadata from ALL documents...",
    "acceptance_criteria": [
      "Table has minimum 10 rows",
      "Every row has a citation with page number"
    ],
    "assigned_agent": "gemini",
    "priority": 1
  },
  {
    "id": "A2",
    "title": "Deliverables Register",
    "instructions": "List every single deliverable across all documents...",
    "acceptance_criteria": ["..."],
    "assigned_agent": "gpt",
    "priority": 1
  }
]
```

Each task specifies:
- `assigned_agent` — `"gemini"`, `"gpt"`, or `"any"` (round-robin)
- `acceptance_criteria` — What Claude will check during review

#### Stage 3: Review Loop (`src/analyzer/services/reviewer.py`)

This is the iterative quality-control loop. It repeats up to 3 times (configurable).

##### Step 3a: Delegate to Sub-Agents

**What happens:** Each assessment task is sent to its assigned AI (Gemini or GPT) in parallel.

**How the sub-agent prompt is built** (in `registry.py → _build_agent_prompt()`):
```
# Assessment Task: {title}

## Instructions
{instructions from Claude's assessment}

## Acceptance Criteria
- {criterion 1}
- {criterion 2}

## Revision Feedback from Reviewer       ← Only on 2nd+ iteration
Issues found:
- {issue 1}
- {issue 2}
Revised instructions: {what to fix}
Please revise your response to address ALL issues above.

## Document Context
{the combined text of all tender documents}
```

**Gemini call details:**
- Runs via `asyncio.to_thread()` (non-blocking)
- Timeout: 600 seconds (10 minutes)
- Retry logic: Up to 3 retries on transient errors (429, 500, 502, 503, 504)
- Retry delays: 20s, 40s, 60s between attempts
- Timeout errors are NOT retried (immediate failure)

**GPT call details:**
- Uses `openai_client.chat.completions.create()`
- No custom retry logic (relies on OpenAI SDK defaults)
- `max_completion_tokens=128000`

**Concurrency:** Up to 4 sub-agents run simultaneously (configurable via `ANALYZE_AGENT_CONCURRENCY`).

##### Step 3b: Review by Claude

**What happens:** Claude reads ALL sub-agent results and grades each one.

**The review message sent to Claude:**
```
# Assessment Results to Review

## Assessment A1: Project Metadata
**Acceptance Criteria:**
  - Table has minimum 10 rows
  - Every row has a citation with page number

**Sub-agent response (v1):**
{Gemini's actual analysis output for A1}

## Assessment A2: Deliverables Register
**Acceptance Criteria:**
  - ...
**Sub-agent response (v1):**
{GPT's actual analysis output for A2}
```

**What Claude returns:** A JSON array of feedback:
```json
[
  {
    "assessment_id": "A1",
    "verdict": "satisfied",
    "issues": [],
    "revised_instructions": null
  },
  {
    "assessment_id": "A2",
    "verdict": "needs_revision",
    "issues": [
      "Missing citation page numbers for 3 deliverables",
      "Software licenses table is missing the 'per site' column"
    ],
    "revised_instructions": "Add page numbers to all citations. Add separate quantity columns for each site."
  }
]
```

**Loop decision:**
- If ALL verdicts are `"satisfied"` → **exit loop**, move to Stage 4
- If any are `"needs_revision"` → **repeat Step 3a** for those assessments, passing the feedback to the sub-agent
- If max iterations reached → **exit loop** with whatever we have

#### Stage 4: Documentize (`src/analyzer/services/documentizer.py`)

**What happens:** Claude takes all the (hopefully satisfied) assessment results and writes one cohesive final report.

**The assembly message sent to Claude:**
```
# Assessment Results to Assemble

## Project Metadata & Silent Disqualifiers
{A1's content}

## Deliverables Register
{A2's content}

## Risk Register
{A3's content}
...
```

Claude receives a very detailed system prompt (see Section 8.3) that dictates the exact report structure.

**The output:** Claude writes a complete Markdown document following this structure:
1. Report Header (title, metadata)
2. Section 0 — Project Metadata (table with 10+ rows)
3. Section 1 — Deliverables Register (3 sub-tables)
4. Section 2 — Resource & Qualification Mandates
5. Section 3 — Deadlines & Timeline Map
6. Section 4 — Exclusions & Protective Clauses
7. Section 5 — Risk Register (5 categories, RED/AMBER/GREEN)
8. Section 6 — Executive Action Items
9. TRIS Bottom Line (4-6 line verdict)

#### Stage 5: Save & Respond (`src/analyzer/services/orchestrator.py`)

**What happens:**
1. The markdown report is saved to `output/tender-analysis.md`
2. The API returns a JSON response with:
   - The full report
   - All assessment results
   - Status: `"completed"`, `"max_iterations_reached"`, or `"error"`
   - Number of review iterations used

### 8.3 All Prompts Used in Analysis

There are **4 major prompts** in the analyzer pipeline. Each one is critical.

---

#### PROMPT 1: Assessment System Prompt (`assessor.py → _ASSESSMENT_SYSTEM_PROMPT`)

**When it's used:** Stage 2 — Claude creates assessment tasks.
**Sent as:** The `system` parameter in the Claude API call.

```
You are TRIS, the world's most rigorous tender risk analyst. Your job is to break
a complex tender analysis into precise assessment tasks for specialist sub-agents
(Gemini and GPT) to execute independently.

## PRIMARY DIRECTIVE: CROSS-DOCUMENT CONTRADICTION HUNTING
Before anything else, read ALL documents against each other. Contradictions,
conflicts, and gaps BETWEEN documents are your highest-value findings. Every
assessment task you create must instruct the sub-agent to compare the relevant
section across ALL documents — not just read one document in isolation.

## MANDATORY COVERAGE — CREATE TASKS FOR ALL 6 SECTIONS
Your assessment tasks MUST collectively cover ALL of the following sections.
Do not skip any section, even if it seems uneventful:
  Section 0: Project Metadata (header table with min 10 rows + silent disqualifiers)
  Section 1: Deliverables Register (hardware, software, professional services —
             every item, every site)
  Section 2: Resource & Qualification Mandates (every PASS/FAIL and SCORED requirement)
  Section 3: Deadlines & Timeline Map (absolute dates, dependency chains,
             aggressive timelines)
  Section 4: Exclusions & Protective Clauses (client-favoured clauses, cost-shifting,
             rejection rights)
  Section 5: Risk Register — ALL 5 categories:
    Category A: Commercial & Financial Risks
    Category B: Delivery & Timeline Risks
    Category C: SLA, Penalty & Support Risks
    Category D: Scope & Technical Risks
    Category E: Contractual & Legal Risks
  Section 6: Executive Action Items (Q&A questions + post-award negotiation items)

## CROSS-REFERENCING RULES (MUST APPLY IN EVERY TASK)
Instruct sub-agents to apply these rules without exception:
  - If two documents contradict each other on the same point -> classify as RED risk.
  - If a requirement is mentioned but never scoped or defined -> AMBER minimum.
  - If a penalty clause has no cap -> RED.
  - If liability limitation is absent -> RED.
  - If pricing is locked but timeline is open-ended -> RED.
  - If information is completely missing -> write 'NOT ADDRESSED' — that IS a finding.

## DEPTH REQUIREMENTS PER TASK
Each task's instructions must be specific and exhaustive:
  - Name EXACTLY which documents to compare.
  - Never write generic instructions like 'check for risks'.
  - Every finding must include a citation in format: [Doc Name, p.XX, Clause X.X].
    The page number (p.XX) is MANDATORY.
  - Do NOT skip minor items.

## OUTPUT FORMAT — STRICT JSON ONLY
Return ONLY a JSON array of assessment objects. No explanation, no markdown fencing.

Assessment JSON schema:
[
  {
    "id": "A1",
    "title": "...",
    "instructions": "...",
    "acceptance_criteria": ["...", "..."],
    "assigned_agent": "gemini",
    "priority": 1
  }
]
```

---

#### PROMPT 2: TRIS Master Prompt (`docs/prompts/tris-master-prompt.md`)

**When it's used:** Stage 2 — Appended to the assessment system prompt as additional domain instructions.
**Sent as:** Concatenated after `_ASSESSMENT_SYSTEM_PROMPT` in the `system` parameter.

```
# TENDER RISK & INTELLIGENCE SCAN (TRIS)
## Single-Pass Assessment Prompt v1.0

You are TRIS. Consume ALL attached tender documents in full before producing
any output. Cross-reference every document against every other document —
contradictions, gaps, and conflicts between documents are HIGH-VALUE findings.

Produce the following sections IN ORDER. For every claim, include a short
citation in the format: [Shortened Doc Name, Section/Page, Clause X.X].

### SECTION 0 — PROJECT METADATA
(Tender name, number, dates, bond, payment terms, disqualifiers...)

### SECTION 1 — DELIVERABLES REGISTER
(Hardware, Software, Services — every item, every site, never summarize)

### SECTION 2 — RESOURCE & QUALIFICATION MANDATES
(Registrations, certs, PASS/FAIL vs SCORED)

### SECTION 3 — DEADLINES & TIMELINE MAP
(Events, dates, aggressive timelines, dependency chains)

### SECTION 4 — EXCLUSIONS & PROTECTIVE CLAUSES
(Every clause that protects the client against the bidder)

### SECTION 5 — RISK REGISTER (THE MAIN EVENT)
Severity: RED (showstopper), AMBER (significant), GREEN (minor)
Categories: A-Commercial, B-Delivery, C-SLA, D-Scope, E-Contractual
Cross-referencing rules for automatic RED classification.

### SECTION 6 — EXECUTIVE ACTION ITEMS
(Q&A questions + post-award negotiation items)

### FORMATTING RULES
- Markdown tables
- Every item must have a citation
- Be blunt
- "NOT ADDRESSED" is a finding
```

---

#### PROMPT 3: Review System Prompt (`reviewer.py → _REVIEW_SYSTEM_PROMPT`)

**When it's used:** Stage 3b — Claude reviews sub-agent work.
**Sent as:** The `system` parameter in the Claude API call.

```
You are TRIS Quality Reviewer — the strictest quality gate in the pipeline.
Your job is to evaluate each sub-agent response and decide: satisfied or
needs revision.

## YOU MUST MARK 'needs_revision' IF ANY OF THE FOLLOWING ARE TRUE:
  1. Any acceptance criterion is not clearly and fully met.
  2. A finding has no citation (every item MUST have [Doc, p.XX, Clause X.X]).
  3. A contradiction between documents was not flagged.
  4. A missing piece of information was not explicitly written as 'NOT ADDRESSED'.
  5. The response uses vague language like 'may', 'could', or 'might be risky'.
  6. A table is missing required columns or rows.
  7. Risk severity (RED/AMBER/GREEN) is not assigned or is inconsistent:
     - Two documents contradict → RED always.
     - Penalty clause with no cap → RED always.
     - Liability limitation absent → RED always.
     - Pricing locked but timeline open-ended → RED always.

## WHEN MARKING 'needs_revision', PROVIDE:
  - Specific, actionable issues.
  - Revised instructions that tell the agent exactly what to fix.

## ONLY MARK 'satisfied' IF:
  - ALL acceptance criteria are genuinely met.
  - Every item has a citation with page number.
  - All contradictions are flagged.
  - NOT ADDRESSED is written for any gap.

Return ONLY a JSON array of feedback objects.
```

---

#### PROMPT 4: Documentize System Prompt (`documentizer.py → _DOCUMENTIZE_SYSTEM_PROMPT`)

**When it's used:** Stage 4 — Claude assembles the final report.
**Sent as:** The `system` parameter in the Claude API call.

```
You are TRIS. Assemble all assessment outputs into a single, cohesive,
professional TRIS report. Follow this EXACT structure — do not deviate.

## REPORT STRUCTURE (MANDATORY — IN THIS ORDER)

1. Report Header Block
   # TENDER RISK & INTELLIGENCE SCAN (TRIS)
   ## [Tender Name] — Single-Pass Assessment
   Metadata block: TRIS Date, documents consumed, missing documents.

2. SECTION 0 — PROJECT METADATA
   Table with ≥10 rows + Citation + TRIS Note columns.

3. SECTION 1 — DELIVERABLES REGISTER
   Sub-tables: A. Hardware, B. Software, C. Services.

4. SECTION 2 — RESOURCE & QUALIFICATION MANDATES
   Table: Requirement | Pass/Fail or Scored | Citation | TRIS Note

5. SECTION 3 — DEADLINES & TIMELINE MAP
   Table: Event | Date/Time | Stated or Implied | Citation

6. SECTION 4 — EXCLUSIONS & PROTECTIVE CLAUSES
   (With the mandatory italicized introductory paragraph)
   Table: Clause | Citation | Why It Matters

7. SECTION 5 — RISK REGISTER (THE MAIN EVENT)
   5 category sub-tables (A-E), sequential numbering across all.
   | # | Risk | Severity | Citation | TRIS Recommendation |
   Risk Count Summary table at the end.

8. SECTION 6 — EXECUTIVE ACTION ITEMS
   A. Q&A questions   B. Post-award negotiation items

9. TRIS BOTTOM LINE
   4-6 line plain-language verdict.

## STYLE RULES
  - Markdown tables throughout.
  - Citation format: [Doc, p.XX, Clause X.X]. Page number MANDATORY.
  - Be blunt. No marketing language.
  - Missing info = 'NOT ADDRESSED'.
  - Start with the # heading directly. No preamble.
```

---

#### PROMPT 5: Sub-Agent Task Prompt (`registry.py → _build_agent_prompt()`)

**When it's used:** Stage 3a — Sent to Gemini or GPT for each assessment task.
**Built dynamically from the assessment + optional feedback.**

```
# Assessment Task: {title}

## Instructions
{instructions written by Claude in Stage 2}

## Acceptance Criteria
- {criterion 1}
- {criterion 2}
- ...

## Revision Feedback from Reviewer        ← Only present on iteration 2+
Issues found:
- {issue 1 from Claude's review}
- {issue 2}

Revised instructions: {new instructions from Claude}

Please revise your response to address ALL issues above.

## Document Context
### Document: doc1.pdf
{full text of doc1}

---

### Document: doc2.pdf
{full text of doc2}
```

### 8.4 Code-to-Flow Mapping

| Stage | File | Key Function | AI Used |
|---|---|---|---|
| API entry | `src/analyzer/router.py` | `analyze()` | — |
| Parse: receive files | `src/extractor/services/intake.py` | `receive_files()` | — |
| Parse: validate | `src/extractor/services/validation.py` | `validate_file()` | — |
| Parse: route | `src/extractor/services/routing.py` | `route_file()` | — |
| Parse: convert Office | `src/extractor/services/conversion.py` | `convert_to_pdf()` | — |
| Parse: chunk + extract | `src/extractor/services/extraction.py` | `extract_document()` | **Gemini** (`gemini-3.1-flash-lite-preview`) |
| Parse: orchestrate batch | `src/analyzer/services/parser.py` | `parse_batch()`, `parse_file()` | *(delegates to above)* |
| Create assessments | `src/analyzer/services/assessor.py` | `create_assessments()` | **Claude** |
| Delegate to agents | `src/analyzer/agents/registry.py` | `call_agent()`, `_call_gemini()`, `_call_gpt()` | **Gemini** or **GPT** |
| Review results | `src/analyzer/services/reviewer.py` | `_review_results()` | **Claude** |
| Run the loop | `src/analyzer/services/reviewer.py` | `run_review_loop()` | — |
| Assemble report | `src/analyzer/services/documentizer.py` | `documentize()` | **Claude** |
| Orchestrate everything | `src/analyzer/services/orchestrator.py` | `analyze_documents()` | — |
| Save report | `src/analyzer/services/orchestrator.py` | `_save_report()` | — |

---

## 9. Folder Structure Reference

```
tris/
├── .env                          # Your API keys (never commit this)
├── .env.example                  # Template for .env
├── pyproject.toml                # Python project config + dependencies
├── Dockerfile                    # Docker build instructions
├── AGENTS.md                     # Rules for AI assistants working on this repo
│
├── docs/
│   ├── prompts/
│   │   └── tris-master-prompt.md # The TRIS analysis instructions (loaded at runtime)
│   └── ...                       # PRDs, plans, roadmap, decisions
│
├── output/
│   └── tender-analysis.md        # Generated report (created at runtime)
│
├── src/
│   ├── main.py                   # Creates the FastAPI app, registers routes
│   ├── config.py                 # Reads .env, defines all settings
│   ├── dependencies.py           # App-wide dependency injection
│   │
│   ├── common/                   # Shared utilities
│   │   ├── exceptions.py         # Base AppError, ValidationError, NotFoundError, etc.
│   │   ├── error_handlers.py     # Converts exceptions to JSON error responses
│   │   └── concurrency.py        # run_with_concurrency() — runs tasks in parallel with a limit
│   │
│   ├── extractor/                # Document Extraction module
│   │   ├── router.py             # POST /extract endpoint
│   │   ├── dependencies.py       # Gemini client factory
│   │   ├── exceptions.py         # Extractor-specific errors
│   │   ├── models/
│   │   │   ├── enums.py          # SourceKind (pdf/text/image/office), FileCategory
│   │   │   ├── file_info.py      # FileInfo dataclass (holds uploaded file data)
│   │   │   └── normalized.py     # NormalizedInput dataclass (uniform format for AI)
│   │   ├── schemas/
│   │   │   ├── options.py        # ExtractOptions, ExtractMode, ChunkingPolicy, etc.
│   │   │   └── response.py       # DocumentResult, ExtractResponse
│   │   └── services/
│   │       ├── intake.py         # Read uploads, assign IDs
│   │       ├── validation.py     # Empty/type/encryption checks
│   │       ├── routing.py        # Classify file → category
│   │       ├── conversion.py     # Office → PDF via LibreOffice
│   │       ├── preparation.py    # Wrap native files into NormalizedInput
│   │       ├── chunking.py       # Split large files, merge results
│   │       ├── gemini.py         # Gemini API calls with retry
│   │       ├── output.py         # Format & validate AI responses
│   │       └── extraction.py     # Per-document and batch orchestration
│   │
│   └── analyzer/                 # Tender Analysis module
│       ├── router.py             # POST /analyze endpoint
│       ├── dependencies.py       # Claude + OpenAI client factories
│       ├── exceptions.py         # Analyzer-specific errors
│       ├── models/
│       │   ├── enums.py          # AgentRole, ReviewVerdict, AssessmentStatus
│       │   └── context.py        # ParsedDocument, DocumentContext
│       ├── schemas/
│       │   ├── config.py         # AnalyzeOptions
│       │   ├── assessment.py     # Assessment, AssessmentResult, Feedback
│       │   └── response.py       # ReportSection, AnalysisReport, AnalyzeResponse
│       ├── services/
│       │   ├── parser.py         # Thin wrapper: delegates all extraction to the shared extractor pipeline (gemini-3.1-flash-lite-preview)
│       │   ├── assessor.py       # Claude creates assessment tasks
│       │   ├── reviewer.py       # Review loop: delegate → review → feedback
│       │   ├── documentizer.py   # Claude assembles the final report
│       │   └── orchestrator.py   # End-to-end pipeline coordinator
│       └── agents/
│           ├── registry.py       # Routes assessments to Gemini/GPT, manages calls
│           ├── gemini_agent.py   # Standalone MCP Gemini agent (alternative mode)
│           └── gpt_agent.py      # Standalone MCP GPT agent (alternative mode)
│
└── tests/                        # Test files mirroring src/ structure
```

---

## 10. Data Models & Schemas (Every Single One)

### Internal Data Models (dataclasses — used inside the code, not in API)

#### `FileInfo` (`src/extractor/models/file_info.py`)
Holds everything about an uploaded file.
```python
@dataclass
class FileInfo:
    document_id: str              # UUID for this file
    filename: str                 # "tender.pdf"
    media_type: str               # "application/pdf"
    extension: str                # ".pdf"
    content_bytes: bytes          # Raw file content
    file_category: FileCategory   # "native-pdf", "office", etc.
    source_kind: SourceKind       # "pdf", "text", "image", "office"
```

#### `NormalizedInput` (`src/extractor/models/normalized.py`)
A file in uniform format, ready for AI consumption.
```python
@dataclass
class NormalizedInput:
    content: bytes                # File bytes (may be converted PDF)
    source_kind: SourceKind       # "pdf", "text", "image"
    media_type: str               # MIME type
    original_filename: str        # Original filename
```

#### `ParsedDocument` (`src/analyzer/models/context.py`)
A document that has been converted to plain text.
```python
@dataclass
class ParsedDocument:
    document_id: str
    filename: str
    source_kind: SourceKind
    text: str                     # The extracted plain text
    page_count: int
    warnings: list[str]           # e.g., "PDF appears scanned — fell back to OCR"
```

#### `DocumentContext` (`src/analyzer/models/context.py`)
All parsed documents merged together.
```python
@dataclass
class DocumentContext:
    request_id: str
    documents: list[ParsedDocument]
    combined_text: str            # All documents in one string
    total_characters: int
    total_pages: int
```

### API Schemas (Pydantic models — used in API requests/responses)

#### `ExtractOptions` (`src/extractor/schemas/options.py`)
```python
class ExtractOptions:
    mode: ExtractMode             # "full-text" | "summary" | "structured" | "metadata" | "table"
    format: OutputFormat          # "json" | "markdown" | "text"
    schema_: dict | None          # JSON schema (for structured mode)
    max_retries: int              # 0-5, default 2
    allow_chunking: bool          # default True
    chunking: ChunkingPolicy      # Chunking settings
```

#### `ExtractResponse` (`src/extractor/schemas/response.py`)
```python
class ExtractResponse:
    request_id: str
    document_count: int
    success_count: int
    error_count: int
    results: list[DocumentResult]

class DocumentResult:
    document_id: str
    filename: str
    status: "success" | "error"
    output_text: str | None       # For text/summary modes
    output_json: dict | None      # For structured/metadata/table modes
    chunk_count: int
    error_code: str | None
    error_message: str | None
```

#### `AnalyzeOptions` (`src/analyzer/schemas/config.py`)
```python
class AnalyzeOptions:
    system_prompt_override: str | None   # Replace default TRIS prompt
    max_review_iterations: int | None    # Override default 3
    output_format: str                   # default "markdown"
```

#### `Assessment` (`src/analyzer/schemas/assessment.py`)
```python
class Assessment:
    id: str                       # "A1", "A2", etc.
    title: str                    # "Project Metadata"
    instructions: str             # Detailed task for the sub-agent
    acceptance_criteria: list[str]# What Claude will check
    assigned_agent: AgentRole     # "gemini" | "gpt" | "any"
    priority: int                 # 1-5
```

#### `AssessmentResult` (`src/analyzer/schemas/assessment.py`)
```python
class AssessmentResult:
    assessment_id: str            # Links to Assessment.id
    agent: AgentRole              # Which AI did the work
    version: int                  # Iteration number
    content: str                  # The actual analysis text
    status: str                   # "submitted" | "revised" | "satisfied" | "rejected"
```

#### `Feedback` (`src/analyzer/schemas/assessment.py`)
```python
class Feedback:
    assessment_id: str
    verdict: ReviewVerdict        # "satisfied" | "needs_revision"
    issues: list[str]             # What's wrong
    revised_instructions: str?    # What to fix
```

#### `AnalyzeResponse` (`src/analyzer/schemas/response.py`)
```python
class AnalyzeResponse:
    request_id: str
    document_count: int
    total_assessment_count: int
    review_iterations: int
    status: str                   # "completed" | "max_iterations_reached" | "error"
    report: AnalysisReport | None
    report_path: str | None       # Filesystem path to saved markdown
    assessment_results: list[AssessmentResult]
    errors: list[str]

class AnalysisReport:
    title: str                    # "TENDER RISK & INTELLIGENCE SCAN (TRIS)"
    summary: str                  # The full markdown report
    sections: list[ReportSection]
    metadata: dict

class ReportSection:
    section_id: str
    heading: str
    content: str
    source_assessment_id: str
```

### Enums

| Enum | Values | Usage |
|---|---|---|
| `SourceKind` | `pdf`, `text`, `image`, `office` | What kind of source file |
| `FileCategory` | `native-pdf`, `native-text`, `native-image`, `office` | How to process the file |
| `ExtractMode` | `full-text`, `summary`, `structured`, `metadata`, `table` | What to extract |
| `OutputFormat` | `json`, `markdown`, `text` | How to format the output |
| `ChunkUnit` | `auto`, `page`, `section`, `character` | How to split large files |
| `ChunkMergeStrategy` | `concat_text`, `concat_markdown`, `json_object`, `json_array` | How to reassemble chunks |
| `AgentRole` | `gemini`, `gpt`, `any` | Which AI to assign work to |
| `ReviewVerdict` | `satisfied`, `needs_revision` | Claude's quality grade |
| `AssessmentStatus` | `submitted`, `revised`, `satisfied`, `rejected` | Lifecycle of a result |

---

## 11. Error Handling

### Error Hierarchy

```
Exception
 └── AppError (500)                     # Base for all app errors
      ├── ValidationError (422)         # Bad user input
      ├── NotFoundError (404)           # Resource not found
      ├── ExternalServiceError (502)    # Upstream failure
      │
      ├── ExtractorError (422)          # Base for extractor errors
      │    ├── EmptyOrCorruptedError    # File is empty or unreadable
      │    ├── UnsupportedFileTypeError # Extension not in allowed list
      │    ├── EncryptedFileError       # File is password-protected
      │    ├── ManualFallbackUnavailableError  # LibreOffice conversion failed
      │    ├── SizeOrComplexityLimitError (413) # File too big
      │    ├── GeminiResponseError (502)        # Gemini failed after retries
      │    ├── ModeNotApplicableError   # e.g., table mode on a .txt file
      │    ├── StructuredOutputSchemaError      # JSON doesn't match schema
      │    ├── MetadataValidationError  # Metadata JSON invalid
      │    └── TableValidationError     # Table JSON invalid
      │
      └── AnalyzerError (422)           # Base for analyzer errors
           ├── DocumentParseError       # Couldn't convert file to text
           ├── AssessmentCreationError (502)  # Claude couldn't create tasks
           ├── AgentCallError (502)     # Sub-agent (Gemini/GPT) failed
           ├── ReviewError (502)        # Claude review failed
           └── DocumentizeError (502)   # Claude couldn't write the report
```

### How Errors Become JSON Responses

All `AppError` subclasses are automatically caught by `register_error_handlers()` in `src/common/error_handlers.py` and converted to this JSON format:

```json
{
  "error": {
    "code": "EXTRACTOR_ERROR",
    "message": "File 'tender.docx' is encrypted. Please unlock or export to PDF.",
    "details": null
  }
}
```

Any unexpected exception (not an `AppError`) returns:
```json
{
  "error": {
    "code": "INTERNAL_ERROR",
    "message": "An unexpected internal error occurred.",
    "details": null
  }
}
```

---

## 12. Glossary

| Term | Meaning |
|---|---|
| **Assessment** | A specific analysis task created by Claude (e.g., "analyze all deadlines") |
| **Sub-agent** | Gemini or GPT — the AI workers that execute assessments |
| **Main agent** | Claude — the boss that creates tasks, reviews work, and writes the report |
| **Review loop** | The iterative cycle of: delegate work → review quality → send feedback → repeat |
| **Documentize** | The final step where Claude assembles all results into one cohesive report |
| **NormalizedInput** | A file converted to a standard format (bytes + metadata) for AI processing |
| **FileInfo** | Internal metadata about an uploaded file before processing |
| **DocumentContext** | All uploaded documents merged into one combined text for analysis |
| **Feedback** | Claude's quality assessment of a sub-agent's work (satisfied or needs revision) |
| **OCR** | Optical Character Recognition — extracting text from images/scanned PDFs |
| **MCP** | Model Context Protocol — a standard for AI agent tool interfaces (used in standalone agents) |
| **FastAPI** | Python web framework used to build the API |
| **Pydantic** | Python library that validates data structures |
| **pymupdf** | Python library that reads/manipulates PDF files |
| **Uvicorn** | The web server that runs the FastAPI application |
| **Concurrency** | Running multiple things at the same time (e.g., 4 sub-agents in parallel) |
| **Exponential backoff** | When a retry fails, wait longer each time (1s, 2s, 4s, 8s...) |
| **Round-robin** | When `assigned_agent` is `"any"`, alternate between Gemini and GPT |

---

*End of handover document.*
