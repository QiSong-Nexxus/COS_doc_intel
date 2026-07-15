# Document intelligence pipeline

Run from the repository root:

```bash
# Build the source-traceable chunk store without making API calls
python -m src.main --index-only

# Build it with an additional LLM-generated summary for every chunk
python -m src.main --index-only --llm-summaries

# Answer a small selection (recommended first run)
python -m src.main --question 1.1 --question 6.1

# Answer every question in outline_v1.md
python -m src.main
```

The index is cached in `output/chunks.jsonl`. PDF chunking follows this hierarchy:

1. Establish primary section boundaries from the PDF TOC.
2. Collect blocks across all pages in each section.
3. Divide sections by nested TOC entries or visually detected subtitles.
4. Split each subsection into token-sized chunks.
5. Prefer existing paragraph/text-block boundaries.
6. Add controlled overlap between adjacent chunks.
7. Preserve section, subsection, pages, bounding boxes, image metadata, token
   count, and previous/next chunk IDs.

If a PDF has no TOC, its filename becomes the section. If no subtitles are found,
the whole section is treated as one subsection. Defaults are 400 tokens with a
50-token target overlap; change them with `--chunk-tokens` and `--chunk-overlap`
and use `--rebuild` to replace an existing cached index.

Answers are written incrementally to `output/answers.jsonl`, with a final JSON
array at `output/answers.json`. Set `GEMINI_API_KEY` and optionally `GEMINI_MODEL`
in `.env`.

Retrieval is hybrid by default: BM25 keyword ranking is combined with semantic
ranking using weighted reciprocal-rank fusion. The local defaults are the free
`all-MiniLM-L6-v2` model from `sentence-transformers` and a persistent Chroma DB
at `output/vector_store`. The embedding model is downloaded on first use.

```bash
# Hybrid (default)
python -m src.main --question 1.1

# Keyword-only fallback; does not load embedding/vector dependencies
python -m src.main --question 1.1 --retrieval bm25

# Adjust providers/models and hybrid weights
python -m src.main --embedding-provider sentence-transformers \
  --embedding-model all-MiniLM-L6-v2 --vector-store chroma \
  --bm25-weight 0.4 --semantic-weight 0.6
```

`EmbeddingProvider` and `VectorStore` protocols plus their factory functions live
in `src/semantic.py`. Add paid API or cloud database adapters there, then expose
their provider names through the existing CLI options without changing retrieval.
Each Chroma record stores a SHA-256 hash of the text used for its embedding, so
subsequent runs embed only new or modified chunks and remove deleted chunks.

Questions labeled `web search` are routed to the `Web Link` stored on that question
in the outline. The collector extracts readable HTML or PDF text and supplies it
to the answering model alongside retrieved document chunks, with URL-based
citations. Placeholder values such as `sample link` and `N/A` make no request.

By default, chunks keep the original deterministic extract in `summary`. Enable
`--llm-summaries` to generate a separate `llm_summary` after chunking; it is cached
and included in retrieval. Failed summary calls leave the original summary intact
and are recorded in `ingestion_errors.json`. Each answer also receives a second
source-consistency check. Use `--no-verify` to halve answer-generation LLM calls,
or `--rebuild` after source documents change.

## Script structure

The Python package is split by pipeline responsibility:

- `main.py` is the command-line entry point. It parses options and starts either
  indexing or the complete question-answering pipeline.
- `pipeline.py` coordinates indexing, cache loading, retrieval, answering, and
  writing `chunks.jsonl`, `answers.jsonl`, and `answers.json`.
- `ingest.py` reads PDF, DOCX, KML/KMZ, Markdown, and text files (including
  supported files inside ZIP archives) and converts them into source-traceable
  hierarchical, token-sized chunks. PDF chunks retain page regions and image
  metadata for every page represented in the chunk.
- `outline.py` parses the Markdown outline tables into structured questions.
- `retrieval.py` combines BM25 keyword scoring and semantic vector search.
- `semantic.py` provides configurable embedding and vector-store adapters; its
  defaults use Sentence Transformers and local Chroma.
- `answering.py` builds the source context, requests a structured answer from
  the configured LLM, optionally verifies it, and formats its citations.
- `models.py` defines the shared `Question`, `Chunk`, `SourceRegion`, and
  `Answer` data structures.
- `review_server.py` serves the local review API and UI, answers individual
  questions, persists results, and renders highlighted PDF source pages.
- `review_ui/` contains the browser UI (`index.html`, `app.js`, and
  `styles.css`) served by `review_server.py`.

The batch execution flow is:

```text
main.py -> pipeline.py -> ingest.py (or cached chunks.jsonl)
                    |-> outline.py
                    |-> retrieval.py -> answering.py -> answers.json/jsonl
```

The review application reuses the same outline, index, retrieval, and answering
modules, so answers generated in the UI have the same structure as batch output.

## Future development notes

- Support external data sources beyond locally or cloud-saved documents, such
  as news and government websites.
- Extract and save document images, then send them to OCR or a vision-language
  model (VLM) to capture information that is not available as text.

## Review UI

After building the index, start the local review application:

```bash
python -m src.review_server
```

Open http://127.0.0.1:8000. The UI lists all indexed documents and all outline
questions. Selecting a question shows its saved result; **Answer question** runs
only that question and updates `answers.json`/`answers.jsonl`. PDF citations show
the referenced text plus a rendered source page with the cited chunk's text-block
bounding boxes highlighted. Use `Ctrl+C` in the terminal to stop the server.
