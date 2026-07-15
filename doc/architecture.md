# AI Document Intelligence — Architecture Design Doc

## 1. Overview

This document describes the architecture for an AI-powered document intelligence
system. The system ingests documents (PDF, Excel), chunks them intelligently using
their table of contents (TOC), generates per-chunk summaries, and uses that
structure to answer questions — routing each question to either a fast factual
lookup path or an LLM-assisted synthesis path. Every answer is traced back to its
exact source location in the original PDF for verification.

The system's outputs feed three downstream consumers:
- A slide deck of Q&A pairs
- A Q&A database for a chatbot
- A chunked database for Retrieval-Augmented Generation (RAG)

---

## 2. Document Ingestion & Chunking

**Input:** Documents in PDF or Excel format.

**Steps:**
1. **Chunk by TOC** — split the document according to its table of contents,
   retaining metadata (TOC entry, page number, section/heading).
2. **Text extraction** — extract text per chunk, tagged with TOC info and page number.
3. **Image extraction** — extract images and associate them with the text of the
   same page, so text and image context travel together.
4. **Chunking** — combine text + image extraction results into unified chunks.
5. **Summary generation** — generate a summary for each chunk (LLM-based or
   hybrid — *open question, see Section 6*), retaining metadata throughout.

```
DOCS (PDF, Excel)
    │
    ▼
Chunk by TOC (keep metadata)
    │
    ├─ Text extraction (TOC, page, section/heading)
    └─ Image extraction (paired with page text)
    │
    ▼
Chunking
    │
    ▼
Generate per-chunk summary (LLM or Hybrid) — keep metadata
```

---

## 3. Data Structure

Each chunk is stored with the following schema:

| Field | Description |
|---|---|
| `id` | Unique chunk identifier |
| `doc_chunk_content` | Raw content (text, image) |
| `toc_info / metadata` | TOC entry, page, section, coordinates |
| `llm_summary_chunk` | Generated summary of the chunk |
| `page` | Page number |
| `coordinates` | Bounding box location within the page |

Once all documents are processed and stored in this structure, the system is
marked **DATA READY** — the precondition for the question-answering stage.

---

## 4. Question Routing & Answering

Questions are managed via a pre-built **Outline / Question List**, where each
question is pre-tagged (no LLM needed for this classification step) as one of:

- **Factual / Lookup** — has a discoverable, verifiable answer in the documents.
- **Synthetic / Judgement** — requires reasoning or synthesis beyond direct lookup.

### 4.1 Factual / Lookup Path
1. Route the question to the correct section/document.
2. Select the correct doc.
3. Locate the relevant chunk using chunk summaries.
4. Use the chunk's text and image content to answer the question.
5. Record the **exact source** (doc, page, coordinates) used for the answer.

### 4.2 Synthetic / Judgement Path
1. Fall back to LLM reasoning.
2. Select the relevant doc(s).
3. Answer **using the doc's content**, not purely synthetic/generated knowledge —
   grounding the judgement-based answer in retrieved source material wherever
   possible.

```
OUTLINE — Question List (pre-tagged: Lookup/Synthesis, Factual/Judgement)
    │
    ▼
For each question → route to correct section
    │
    ├─ Factual/Lookup ──▶ Select doc ─▶ Select chunk (via summaries)
    │                                 ─▶ Answer from text & image
    │                                 ─▶ Record exact source
    │
    └─ Synthetic/Judgement ──▶ LLM fallback ─▶ Select doc
                                            ─▶ Answer grounded in doc (not synthetic)
```

---

## 5. Answer Verification & Output

1. **Bounding box traceback** — go back to the original PDF to locate the
   bounding box of the source content.
2. **Answer** produced.
3. **Reverse double-check** — verify the answer maps back correctly to its
   original source (answer → source consistency check).
4. **Q&A pairs** generated from this verified process feed three outputs:
   - **Slides** — Q&A pairs formatted into a slide deck.
   - **Chatbot DB** — Q&A pairs stored as a database for chatbot retrieval.
   - **RAG DB** — the underlying chunked database, reused for retrieval-augmented
     generation.

```
Go back to PDF for bounding boxes
    │
    ▼
Answer
    │
    ▼
Reverse double-check (Answer → Original source)
    │
    ▼
Q-A pairs
    │
    ├─▶ Slides
    ├─▶ Q-A pairs DB (chatbot)
    └─▶ Chunked DB (RAG)
```

---

## 6. Open Questions / Decisions to Finalize

- **Chunk summary generation:** LLM-only vs. hybrid (rule-based + LLM)? Hybrid
  may reduce cost/latency but needs evaluation for summary quality.
- **Question pre-tagging:** how are questions initially classified as
  Factual/Lookup vs. Synthetic/Judgement — manual curation, a lightweight
  classifier, or heuristics?
- **Source of truth for judgement questions:** define how strictly synthetic
  answers must be grounded in retrieved docs vs. general LLM knowledge.
- **Bounding box extraction method:** confirm PDF library/approach for reliably
  mapping text/image chunks back to page coordinates.

---

## 7. Summary

The pipeline converts raw documents into a structured, summarized, and
source-traceable knowledge base. Questions are efficiently routed between fast
factual lookups and LLM-assisted synthesis, and every answer is verified against
its original source before being packaged into slides, a chatbot database, and a
RAG-ready chunk store.