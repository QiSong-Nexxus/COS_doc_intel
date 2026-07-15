from __future__ import annotations

import json
from typing import Callable

from .models import Answer, Chunk, Question, WebSource

ANSWER_SCHEMA = {
    "type": "object", "properties": {
        "answer": {"type": "string"},
        "status": {"type": "string", "enum": ["answered", "partial", "not_found"]},
        "confidence": {"type": "string", "enum": ["high", "medium", "low"]},
        "citation_ids": {"type": "array", "items": {"type": "string"}},
        "caveats": {"type": "array", "items": {"type": "string"}},
    }, "required": ["answer", "status", "confidence", "citation_ids", "caveats"],
}
VERIFY_SCHEMA = {
    "type": "object", "properties": {
        "supported": {"type": "boolean"},
        "issues": {"type": "array", "items": {"type": "string"}},
        "corrected_answer": {"type": "string"},
    }, "required": ["supported", "issues", "corrected_answer"],
}


def _context(chunks: list[Chunk], web_sources: list[WebSource] | None = None,
             max_total_chars: int = 28000) -> str:
    parts, used = [], 0
    web_sources = web_sources or []
    document_limit = max_total_chars - min(8000, max_total_chars // 3) if web_sources else max_total_chars
    for chunk in chunks:
        label = f"SOURCE_ID: {chunk.id}\nDOCUMENT: {chunk.document}\nPAGES: {chunk.pages or 'n/a'}\nCONTENT:\n{chunk.content}"
        if used + len(label) > document_limit:
            label = label[:max(0, document_limit - used)]
        if label: parts.append(label); used += len(label)
        if used >= document_limit: break
    for source in web_sources:
        label = f"SOURCE_ID: {source.id}\nWEB TITLE: {source.title}\nURL: {source.url}\nCONTENT:\n{source.content}"
        if used + len(label) > max_total_chars:
            label = label[:max(0, max_total_chars - used)]
        if label: parts.append(label); used += len(label)
        if used >= max_total_chars: break
    return "\n\n---\n\n".join(parts)


def answer_question(question: Question, chunks: list[Chunk], model: str | None = None,
                    verify: bool = True, generator: Callable | None = None,
                    web_sources: list[WebSource] | None = None) -> Answer:
    if generator is None:
        from llm.llm_connection import generate_json
        generator = generate_json
    web_sources = web_sources or []
    context = _context(chunks, web_sources)
    prompt = f"""You are a rigorous commercial real-estate document analyst.
Answer only from the supplied source excerpts. Never fill gaps with general knowledge.
For lookup mode, extract the answer directly and concisely. For synthesis mode, combine only supported facts and clearly label analytical judgments.
If the supplied sources do not answer all requested parts, say exactly what is missing. Every factual assertion must be supported by one or more SOURCE_ID values.

QUESTION ID: {question.id}
SECTION: {question.section}
ANSWER MODE: {question.answer_mode}
QUESTION: {question.text}

SOURCES:
{context}
"""
    raw = json.loads(generator(prompt, ANSWER_SCHEMA, model=model))
    by_id = {c.id: c for c in chunks}
    cited = [by_id[cid] for cid in raw["citation_ids"] if cid in by_id]
    web_by_id = {source.id: source for source in web_sources}
    cited_web = [web_by_id[cid] for cid in raw["citation_ids"] if cid in web_by_id]
    verification = {}
    if verify and raw["status"] != "not_found":
        verify_prompt = f"""Reverse-check this proposed answer against the source excerpts. Flag unsupported claims, contradictions, or missing qualifications. If unsupported, return a corrected answer using only the sources; otherwise repeat the original answer in corrected_answer.
QUESTION: {question.text}
PROPOSED ANSWER: {raw['answer']}
SOURCES:\n{context}"""
        verification = json.loads(generator(verify_prompt, VERIFY_SCHEMA, model=model))
        if not verification["supported"] and verification["corrected_answer"].strip():
            raw["answer"] = verification["corrected_answer"].strip()
            raw["confidence"] = "low"
    citations = []
    for chunk in cited:
        citations.append({
            "chunk_id": chunk.id, "document": chunk.document, "pages": chunk.pages,
            "headings": chunk.headings,
            "coordinates": [r.coordinates for r in chunk.regions if r.coordinates],
            "excerpt": chunk.summary,
        })
    for source in cited_web:
        citations.append({
            "source_id": source.id, "source_type": "web",
            "title": source.title, "url": source.url,
            "excerpt": source.content[:600],
        })
    return Answer(question.id, question.text, question.answer_mode, raw["answer"],
                  raw["status"], raw["confidence"], citations, raw["caveats"], verification)
