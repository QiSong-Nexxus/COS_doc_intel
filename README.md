# Document intelligence pipeline

This project ingests a local project data room, builds source-traceable document
chunks, retrieves relevant evidence for a structured question outline, and uses a
configured Gemini/Gemma model to generate cited answers. It supports optional LLM
chunk summaries, hybrid BM25 and semantic retrieval, incremental local vector
indexing, TOC/bookmark-based PDF chunking, page-level visual classification, OCR
for scanned pages, rendered PDF page images, optional VLM visual summaries,
Gemini Google Search grounding for web-routed questions, answer verification, and
a local review UI.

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
GEMINI_SEARCH_MODEL=optional-google-search-model-override
GEMINI_VISION_MODEL=optional-vision-model-override
```

OCR is enabled by default for PDF pages classified with `needs_ocr`. It uses
PyMuPDF's Tesseract-backed OCR support, so Tesseract and language data must be
installed locally for OCR text to be produced. Optional OCR settings:

```text
OCR_ENABLED=1
OCR_LANGUAGE=eng
OCR_DPI=200
PAGE_IMAGE_DPI=160
VISUAL_SUMMARY_MAX_PAGES=50
VISUAL_ANSWER_MAX_IMAGES=3
```

The embedding model is local and does not require an API key. The default
Sentence Transformers model is downloaded on its first semantic retrieval run.
For OCR on scanned pages, install the system Tesseract binary separately, for
example with `brew install tesseract` on macOS.

## Quick start

Run commands from the repository root:

```bash
# Build chunks with page classification and OCR for scanned pages;
# no answer-generation or embedding calls
python -m src.main --index-only

# Build chunks and generate an additional LLM summary for each chunk
python -m src.main --index-only --llm-summaries

# Build chunks, render visual pages, and generate VLM visual summaries
python -m src.main --index-only --visual-summaries

# Answer selected questions using hybrid retrieval
python -m src.main --question 1.1 --question 6.1

# Answer every question in doc/outline_v1.md
python -m src.main

# Display question IDs
python -m src.main --list-questions
```

`--index-only` always writes a fresh `output/chunks.jsonl`. For answering runs,
use `--rebuild` when source documents or chunking settings change; otherwise the
answering pipeline reuses `output/chunks.jsonl` when that cache exists. Use
`--rebuild --visual-summaries` when you want an answering run to refresh page
images and VLM summaries after changing visual-processing settings.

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

PDF ingestion follows a TOC/bookmark-first hierarchy:

1. Establish primary section boundaries from the PDF table of contents.
2. Collect text blocks across all pages belonging to each section.
3. Divide sections using nested TOC/bookmark entries when present.
4. Classify each page for text, image, scanned, table-candidate, and visual needs.
5. Run OCR for pages classified with `needs_ocr`.
6. Split each section/subsection into token-sized chunks, preserving paragraph and
   PDF text-block boundaries where possible.
7. Add controlled overlap and preserve hierarchy, source locations, images, page
   analysis, token counts, and adjacency.

If a PDF has no TOC, the filename becomes its section. Sections are not split by
visually detected headings, captions, or callouts; only nested TOC/bookmark
entries create subsections before token splitting.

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
  "page_analysis": [],
  "previous_chunk_id": "...",
  "next_chunk_id": "..."
}
```

`regions` retain page numbers, extracted text, region kind, and PDF bounding
boxes so citations can be mapped back to the source page. Supported region kinds
are `body_text`, `heading`, `caption`, `table_text`, `footer`,
`image_placeholder`, `ocr_text`, and `visual_summary`. Current ingestion tags
normal extracted content as `body_text`, TOC/bookmark-matching PDF blocks plus
Markdown and DOCX heading-style paragraphs as `heading`, image-adjacent
figure/table/exhibit-style labels as `caption`, repeated bottom PDF page
furniture and DOCX footers as `footer`, image-only PDF page placeholders as
`image_placeholder`, OCR output as `ocr_text`, and VLM page descriptions as
`visual_summary`.

### Image handling

PDF images are currently represented as metadata:

```json
{
  "page": 12,
  "xref": 45,
  "coordinates": [72.0, 110.0, 420.0, 350.0]
}
```

A chunk receives metadata for embedded PDF images on every page represented by
that chunk. If a PDF page contains images but no extractable text, ingestion
creates an `[Image-only PDF page]` region so the page remains traceable.

Each PDF chunk also includes `page_analysis` entries for its pages. Page analysis
records classify pages with kinds such as `text`, `image`, `scanned`,
`table_candidate`, `visual_candidate`, `mixed`, and `empty`; record text/image
area ratios, vector shape counts, and signals; and set `needs_ocr`,
`needs_table_extraction`, and `needs_vlm` flags for downstream processors. OCR
status fields record whether OCR was attempted, disabled, successful, returned no
text, or failed.

Pages where `needs_ocr` or `needs_vlm` is true are rendered to PNG files under
`output/page_images/` during indexing, and the path is stored on the page's
`page_analysis` entry. These rendered page images are reused by OCR/VLM
processors and can be passed to the multimodal answer model for visual questions.

For pages where `needs_ocr` is true, successful OCR creates searchable
`ocr_text` regions that are included in chunk content and downstream retrieval.
OCR is best for scanned text and labels where exact wording matters.

When `--visual-summaries` is enabled, pages where `needs_vlm` is true are sent to
the configured Gemini vision model and the resulting `visual_summary` regions are
included in chunk content and downstream retrieval. VLM summaries are best for
site plans, maps, electrical single-line diagrams, zoning exhibits, charts,
aerial photos, constraint diagrams, and other pages where spatial relationships
or visual interpretation matter.

For answer generation, rendered page images are passed to the multimodal model
when the question source modality is visual/Both or retrieved chunks contain
`needs_vlm` pages. The prompt still includes text evidence and citation IDs, so
the answer can cite the retrieved chunks while using images as visual evidence.
The current pipeline does not extract embedded image bytes, create structured
row/column table text, or embed images directly.

### OCR processing

OCR runs during PDF indexing, before chunks are written to `chunks.jsonl`.

The OCR path is:

1. Extract normal PDF text blocks first.
2. Analyze each page in `src/page_analysis.py`.
3. Mark pages as `needs_ocr` when they look scanned or image-heavy with little
   extractable text.
4. Render pages marked `needs_ocr` to PNG files under `output/page_images/`.
5. Run PyMuPDF's Tesseract-backed `get_textpage_ocr(...)` on those pages.
6. Convert OCR output into `SourceRegion` entries with `kind: "ocr_text"`.
7. Append OCR text to the chunk content so it participates in retrieval,
   summaries, citations, and downstream answering.
8. Store OCR status and counts in each page's `page_analysis` record.

The relevant output fields are:

```json
{
  "page_analysis": [
    {
      "page": 12,
      "page_kinds": ["image", "scanned", "visual_candidate"],
      "needs_ocr": true,
      "ocr_status": "success",
      "ocr_text_chars": 1842,
      "rendered_image_path": "output/page_images/example/page_012.png"
    }
  ],
  "regions": [
    {
      "page": 12,
      "kind": "ocr_text",
      "text": "..."
    }
  ]
}
```

OCR statuses are:

- `not_needed` - page did not require OCR
- `disabled` - `OCR_ENABLED=0`
- `success` - OCR text was added to the chunk
- `no_text` - OCR ran but returned no useful text
- `failed` - OCR raised an error, usually because Tesseract is missing or the
  requested language data is unavailable

To rebuild the index and rerun OCR:

```bash
python -m src.main --index-only
```

For an answering run that should rebuild the cache first:

```bash
python -m src.main --rebuild
```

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
- `web search` — answer with Gemini Google Search grounding, using local
  summaries only as project context
- `other` — analysis, calculation, expert judgment, or stakeholder input

Supported answer modes are `lookup` and `synthesis`. The parser remains compatible
with older outline tables that do not yet contain Data Source or Web Link columns.

## Per-question web collection

For a question labeled `web search`, the pipeline sends the outline question to
Gemini with the Google Search grounding tool enabled. Retrieved chunk summaries
are included only to disambiguate the project, site, geography, utility, or
jurisdiction. The local document chunks are not passed as answer evidence for
web-routed questions.

The collector records Gemini grounding metadata as web citations, including the
queries used, source titles, URLs, supported excerpts, and inline citation links
inserted into the answer text.

To smoke-test Google Search grounding outside the full pipeline, run:

```bash
python llm/web_search_test.py
```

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

The top retrieved chunks and web-grounded evidence when applicable are passed to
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
├── ingestion_errors.json    # ingestion, OCR, LLM-summary, and VLM-summary failures
├── page_images/             # rendered PDF pages for OCR/VLM processing
├── vector_store/            # persistent local Chroma database
├── answers.jsonl            # incrementally rewritten answer records
└── answers.json             # final answer array
```

`chunks.jsonl` is created during indexing. `page_images/` is populated for PDF
pages classified as needing OCR or VLM processing. Chroma is initialized when
semantic or hybrid retrieval constructs a retriever; `--index-only` by itself
does not build embeddings. Answers are written after every question so partial
batch progress is retained.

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
- `src/pipeline.py` — indexing, cache loading, retrieval, web search, and answering
- `src/ingest.py` — document extraction, OCR integration, and TOC/bookmark chunking
- `src/summarization.py` — optional per-chunk LLM summaries
- `src/outline.py` — outline table parsing and question routing metadata
- `src/retrieval.py` — BM25, semantic, and hybrid ranking
- `src/semantic.py` — embedding and vector-store adapters
- `src/page_analysis.py` — PDF page feature extraction and classification
- `src/visual_summarization.py` — optional VLM summaries for rendered PDF pages
- `src/web_collection.py` — Gemini Google Search grounding for web-routed questions
- `src/answering.py` — structured text and multimodal answering, verification, and citation formatting
- `src/models.py` — shared question, chunk, source, and answer data models
- `src/review_server.py` — local review API and source-page rendering
- `src/review_ui/` — browser review interface
- `llm/llm_connection.py` — Gemini/Gemma text, vision, and JSON client helpers
- `llm/web_search_test.py` — standalone Gemini Google Search grounding smoke test

The batch flow is:

```text
documents ─▶ extraction ─▶ page analysis ─▶ OCR/rendered page images
                         └───────────────▶ TOC/bookmark chunking
                                            │
                                            ├─ optional LLM summaries
                                            ├─ optional VLM summaries
                                            ▼
                                      chunks.jsonl
                                            │
outline ─▶ question routing ─▶ BM25 + Chroma semantic search
                 │                          │
                 └─ web-labeled question ─▶ Gemini Google Search
                                            │
                                            ▼
                         text/multimodal answer LLM ─▶ verification ─▶ answers
```

## Current limitations and next steps

- PDFs without a TOC/bookmarks fall back to filename-level sectioning before
  token splitting.
- Table text is currently extracted as ordinary PDF text blocks rather than a
  structured row/column representation; table-like pages are only flagged as
  `table_candidate`.
- Repeated top/bottom headers and footers are filtered heuristically; watermarks
  and duplicated text layers are not yet systematically filtered.
- Embedded images are metadata-only; rendered PDF page images are saved for pages
  needing OCR/VLM, OCR extracts text for scanned pages when Tesseract is
  available, and VLM summaries are opt-in with `--visual-summaries`.
- Web-routed questions use Gemini Google Search grounding. The pipeline records
  returned grounding metadata, but does not crawl arbitrary sites itself.
- LLM confidence is not yet calibrated from retrieval strength, citation coverage,
  or source agreement.
