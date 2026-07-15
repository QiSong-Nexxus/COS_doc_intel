# Document intelligence pipeline

Run from the repository root:

```bash
# Build the source-traceable chunk store without making API calls
python -m src.main --index-only

# Answer a small selection (recommended first run)
python -m src.main --question 1.1 --question 6.1

# Answer every question in outline_v1.md
python -m src.main
```

The index is cached in `output/chunks.jsonl`. Each PDF chunk retains its document,
page, section heading, image metadata, and exact text-block bounding boxes. Answers
are written incrementally to `output/answers.jsonl`, with a final JSON array at
`output/answers.json`. Set `GEMINI_API_KEY` and optionally `GEMINI_MODEL` in `.env`.

By default, each answer receives a second source-consistency check. Use
`--no-verify` to halve LLM calls, or `--rebuild` after source documents change.

## Script structure

The Python package is split by pipeline responsibility:

- `main.py` is the command-line entry point. It parses options and starts either
  indexing or the complete question-answering pipeline.
- `pipeline.py` coordinates indexing, cache loading, retrieval, answering, and
  writing `chunks.jsonl`, `answers.jsonl`, and `answers.json`.
- `ingest.py` reads PDF, DOCX, KML/KMZ, Markdown, and text files (including
  supported files inside ZIP archives) and converts them into source-traceable
  chunks. PDF chunks retain page regions and image metadata.
- `outline.py` parses the Markdown outline tables into structured questions.
- `retrieval.py` ranks chunks for each question with BM25 scoring and
  section-to-document-category hints.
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

- After chunking, use an LLM to summarize each chunk's content.
- Use embedding models to retrieve relevant chunks when answering questions.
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
