from __future__ import annotations

from typing import Callable

from .models import Chunk


def summarize_chunks(chunks: list[Chunk], model: str | None = None,
                     generator: Callable[..., str] | None = None) -> list[dict]:
    """Populate missing LLM summaries, retaining deterministic chunk summaries.

    A failed request does not make the index unusable: the chunk keeps its original
    summary and the failure is returned for inclusion in the ingestion error log.
    """
    if generator is None:
        from llm.llm_connection import generate
        generator = generate

    errors = []
    for chunk in chunks:
        if chunk.llm_summary is not None:
            continue
        prompt = f"""Summarize this document chunk for semantic retrieval.
Preserve important names, dates, quantities, commitments, risks, and conclusions.
Use only the supplied content, do not add facts, and return only the concise summary.

DOCUMENT: {chunk.document}
PAGES: {chunk.pages or 'n/a'}
HEADINGS: {', '.join(chunk.headings) or 'n/a'}

CONTENT:
{chunk.content}
"""
        try:
            summary = generator(prompt, model=model).strip()
            if not summary:
                raise ValueError("LLM returned an empty chunk summary")
            chunk.llm_summary = summary
        except Exception as exc:
            errors.append({
                "document": chunk.document,
                "chunk_id": chunk.id,
                "stage": "llm_summary",
                "error": str(exc),
            })
    return errors
