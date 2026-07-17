# Document intelligence pipeline

This project ingests a local project data room, builds source-traceable document
chunks, retrieves relevant evidence for a structured question outline, and uses a
configured Gemini/Gemma model to generate cited answers. It supports optional LLM
chunk summaries, hybrid BM25 and semantic retrieval, incremental local vector
indexing, per-question web sources, answer verification, and a local review UI.

## Setup

Create or activate a virtual environment, then install the dependencies:

```bash
python -m venv ../venv
source ../venv/bin/activate
python -m pip install -r requirements.txt
```

Set the LLM credentials in `.env` or the shell:

```text
GEMINI_API_KEY=your-api-key
GEMINI_MODEL=optional-model-override
```

The embedding model is local and does not require an API key. The default
Sentence Transformers model is downloaded on its first semantic retrieval run.

## Quick start

Run commands from the repository root:

```bash
# Build chunks only; no answer-generation or embedding calls
python -m src.main --index-only

# Build chunks and generate an additional LLM summary for each chunk
python -m src.main --index-only --llm-summaries

# Answer selected questions using hybrid retrieval
python -m src.main --question 1.1 --question 6.1

# Answer every question in doc/outline_v1.md
python -m src.main

# Display question IDs
python -m src.main --list-questions
```

Use `--rebuild` when source documents or chunking settings change. Without it,
the answering pipeline reuses `output/chunks.jsonl` when that cache exists.

## Supported inputs

The ingester reads:

- PDF
- DOCX
- KML and KMZ
- Markdown and plain text
- Supported documents contained in ordinary ZIP archives

Hidden files are ignored. Per-document failures are recorded in
`output/ingestion_errors.json` without discarding successfully ingested files.

## Hierarchical chunking

PDF ingestion follows a seven-step hierarchy:

1. Establish primary section boundaries from the PDF table of contents.
2. Collect text blocks across all pages belonging to each section.
3. Divide sections using nested TOC entries or visually detected subtitles.
4. Split each subsection into token-sized chunks.
5. Preserve paragraph and PDF text-block boundaries where possible.
6. Add controlled overlap between adjacent chunks.
7. Preserve hierarchy, source locations, images, token counts, and adjacency.

If a PDF has no TOC, the filename becomes its section. If a section has no
detected subtitles, the complete section is treated as a single subsection before
token splitting. Subtitle detection uses formatting signals such as font size,
bold text, line count, and title-like length, so it remains heuristic for PDFs.

Non-PDF text is divided at paragraph boundaries and then split by the same token
limit. Oversized individual blocks are split into overlapping token windows.

Defaults are 400 tokens per chunk and a target overlap of 50 tokens:

```bash
python -m src.main --index-only \
  --chunk-tokens 400 \
  --chunk-overlap 50
```

Each stored chunk includes fields such as:

```json
{
  "id": "stable-chunk-id",
  "document": "06_Utilities/power-study.pdf",
  "category": "06_Utilities",
  "content": "...",
  "summary": "...",
  "llm_summary": null,
  "section": "Grid Power",
  "subsection": "Interconnection Capacity",
  "token_count": 386,
  "pages": [12, 13],
  "headings": ["Grid Power", "Interconnection Capacity"],
  "regions": [],
  "images": [],
  "previous_chunk_id": "...",
  "next_chunk_id": "..."
}
```

`regions` retain page numbers, extracted text, and PDF bounding boxes so citations
can be mapped back to the source page.

### Image handling

PDF images are currently represented as metadata:

```json
{
  "page": 12,
  "xref": 45,
  "coordinates": [72.0, 110.0, 420.0, 350.0]
}
```

A chunk receives metadata for images on every page represented by that chunk. If
a PDF page contains images but no extractable text, ingestion creates an
`[Image-only PDF page]` region so the page remains traceable.

The current pipeline does not extract image bytes, run OCR, generate visual
descriptions, embed images, or send them to the answering model. Image metadata is
therefore useful for source review and future visual processing, but image content
does not currently contribute to retrieval or answers.

## Chunk summaries

Every chunk keeps the original deterministic summary in `summary`. It is a
whitespace-normalized extract capped at 600 characters and requires no API call.

Enable `--llm-summaries` to run an additional post-chunking LLM step and populate
`llm_summary`:

```bash
python -m src.main --index-only --llm-summaries
```

The original summary is never replaced. LLM summaries are included in retrieval.
If a summary call fails, the original summary remains available and the failure is
written to `ingestion_errors.json`. Existing caches are upgraded by generating
only missing LLM summaries.

## Question outline and source routing

Questions come from `doc/outline_v1.md`. Each question has:

- ID
- Question
- Type
- Source modality (`Text`, `Both`, and similar values)
- Data Source
- Web Link
- Answer Mode

Supported `Data Source` values are:

- `vendor document` — answer primarily from the local data room
- `web search` — supplement local chunks with the question's `Web Link`
- `other` — analysis, calculation, expert judgment, or stakeholder input

Supported answer modes are `lookup` and `synthesis`. The parser remains compatible
with older outline tables that do not yet contain Data Source or Web Link columns.

## Per-question web collection

For a question labeled `web search`, the pipeline reads its `Web Link` directly
from the outline. It does not use a separate website command-line setting.

For a valid HTTP(S) link, the collector:

- downloads up to 5 MB with a 20-second timeout;
- extracts readable text from HTML while ignoring scripts and styles;
- extracts text from linked PDFs with `pypdf`;
- records the final URL, page title, content, and a stable web source ID; and
- supplies that evidence alongside retrieved vendor-document chunks.

`sample link`, `N/A`, and other non-URL placeholders make no request. Web evidence
can be cited in answers using its title and URL. This is direct linked-page
collection, not a general-purpose search-engine implementation.

## Hybrid retrieval

Retrieval is hybrid by default and combines two independently ranked lists:

1. BM25 keyword ranking over chunk content, headings, and summaries, including
   outline-to-document-category boosts.
2. Semantic ranking using local Sentence Transformers embeddings and Chroma.

The rankings are combined with weighted reciprocal-rank fusion. This lets exact
terms such as parcel IDs or rate names benefit from BM25 while conceptually
related wording can still be found through embeddings.

The local defaults are:

- Embedding provider: `sentence-transformers`
- Embedding model: `all-MiniLM-L6-v2`
- Vector store: persistent Chroma
- Vector-store path: `output/vector_store`
- BM25 weight: `0.5`
- Semantic weight: `0.5`

```bash
# Hybrid retrieval (default)
python -m src.main --question 1.1

# Keyword-only mode; does not load the embedding model or Chroma
python -m src.main --question 1.1 --retrieval bm25

# Semantic-only mode
python -m src.main --question 1.1 --retrieval semantic

# Tune hybrid retrieval
python -m src.main --question 1.1 \
  --embedding-model all-MiniLM-L6-v2 \
  --vector-store-path output/vector_store \
  --bm25-weight 0.4 \
  --semantic-weight 0.6
```

Each chunk has its own vector. The embedded text combines its hierarchy,
summaries, and content. Each Chroma record stores a SHA-256 content hash. On later
runs, unchanged chunks reuse their vectors, new or modified chunks are embedded,
and records for deleted chunks are removed.

`EmbeddingProvider` and `VectorStore` protocols in `src/semantic.py` isolate the
local implementations. Paid embedding APIs and cloud vector databases can be
added as adapters without changing the hybrid ranking logic.

## Answer generation and verification

The top retrieved chunks—and linked web evidence when applicable—are passed to
the configured LLM. The model returns structured JSON containing:

- answer text
- status: `answered`, `partial`, or `not_found`
- confidence: `high`, `medium`, or `low`
- cited source IDs
- caveats

By default, a second LLM call reverse-checks the proposed answer against the same
sources. Use `--no-verify` to skip that call:

```bash
python -m src.main --question 1.1 --no-verify
```

Confidence is currently selected by the answering LLM rather than calculated
from a deterministic retrieval score. If verification identifies unsupported
claims and supplies a corrected answer, confidence is forced to `low`. Pipeline
errors also produce `low` confidence with `status: error`.

Document citations contain the chunk ID, document, pages, headings, coordinates,
and summary excerpt. Web citations contain the web source ID, title, URL, and an
excerpt.

## Outputs and caching

The default `output/` directory contains:

```text
output/
├── chunks.jsonl             # source-traceable chunk cache
├── ingestion_errors.json    # ingestion and LLM-summary failures
├── vector_store/            # persistent local Chroma database
├── answers.jsonl            # incrementally rewritten answer records
└── answers.json             # final answer array
```

`chunks.jsonl` is created during indexing. Chroma is initialized when semantic or
hybrid retrieval constructs a retriever; `--index-only` by itself does not build
embeddings. Answers are written after every question so partial batch progress is
retained.

## Review UI

Start the local review application after building the index:

```bash
python -m src.review_server
```

Open `http://127.0.0.1:8000`. The UI lists indexed documents and outline
questions, runs individual questions, and persists results to the same answer
files as batch execution. PDF citations can render the source page with the cited
text-region bounding boxes highlighted. Question details expose source modality,
Data Source, Web Link, and answer mode; the question list can be filtered by Data
Source. Document and web citations are rendered separately, and document entries
show chunk, page, section, and image-reference counts.

The review UI intentionally uses BM25-only retrieval for every **Answer question**
action, so it does not load Sentence Transformers or Chroma. Hybrid and semantic
retrieval remain available through `src.main`. The review server supports
chunk-size, model, top-k, and verification settings. Run this for its complete
option list:

```bash
python -m src.review_server --help
```

## Package structure

- `src/main.py` — batch command-line entry point
- `src/pipeline.py` — indexing, cache loading, retrieval, web collection, and answering
- `src/ingest.py` — document extraction and hierarchical token chunking
- `src/summarization.py` — optional per-chunk LLM summaries
- `src/outline.py` — outline table parsing and question routing metadata
- `src/retrieval.py` — BM25, semantic, and hybrid ranking
- `src/semantic.py` — embedding and vector-store adapters
- `src/web_collection.py` — per-question linked HTML/PDF collection
- `src/answering.py` — structured answering, verification, and citation formatting
- `src/models.py` — shared question, chunk, source, and answer data models
- `src/review_server.py` — local review API and source-page rendering
- `src/review_ui/` — browser review interface
- `llm/llm_connection.py` — Gemini/Gemma client configuration

The batch flow is:

```text
documents ─▶ hierarchical chunking ─▶ optional LLM summaries ─▶ chunks.jsonl
                                                            │
outline ─▶ question routing ─▶ BM25 + Chroma semantic search│
                 │                                          │
                 └─ web-labeled question ─▶ linked web page │
                                                            ▼
                                  answer LLM ─▶ verification ─▶ answers
```

## Current limitations and next steps

- PDF subtitle detection is heuristic and may confuse captions or callouts with
  subtitles in unusual layouts.
- Table text is currently extracted as ordinary PDF text blocks rather than a
  structured row/column representation.
- Repeated headers, footers, watermarks, and duplicated text layers are not yet
  systematically filtered.
- Images are metadata-only; OCR and vision-language processing are not yet
  implemented.
- Web collection reads one configured link per question and does not crawl or run
  a general web search.
- LLM confidence is not yet calibrated from retrieval strength, citation coverage,
  or source agreement.
