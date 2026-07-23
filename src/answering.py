from __future__ import annotations

import json
import os
import re
from pathlib import Path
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

INLINE_SOURCE_RE = re.compile(
    r"\s*[\[(]\s*SOURCE_IDS?\s*:\s*([^\])]+)\s*[\])]",
    re.IGNORECASE,
)
SOURCE_ID_RE = re.compile(r"\b(?:web:)?[a-z0-9][a-z0-9:_-]{7,}\b", re.IGNORECASE)


def _int_env(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, str(default)))
    except ValueError:
        return default


VISUAL_ANSWER_MAX_IMAGES = _int_env("VISUAL_ANSWER_MAX_IMAGES", 3)


def strip_inline_source_ids(text: str) -> tuple[str, list[str]]:
    """Remove parenthesized SOURCE_ID markers and return the IDs they contained."""
    inline_ids: list[str] = []

    def remove(match: re.Match) -> str:
        inline_ids.extend(SOURCE_ID_RE.findall(match.group(1)))
        return ""

    cleaned = INLINE_SOURCE_RE.sub(remove, text)
    cleaned = re.sub(r"[ \t]+([,.;:!?])", r"\1", cleaned)
    cleaned = re.sub(r"[ \t]{2,}", " ", cleaned)
    cleaned = re.sub(r" *\n *", "\n", cleaned).strip()
    return cleaned, list(dict.fromkeys(inline_ids))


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


def _question_wants_visuals(question: Question) -> bool:
    source_type = (question.source_type or "").lower()
    return "both" in source_type or "image" in source_type or "visual" in source_type


def _visual_image_paths(question: Question, chunks: list[Chunk]) -> list[str]:
    if not (_question_wants_visuals(question) or any(
        analysis.needs_vlm
        for chunk in chunks
        for analysis in chunk.page_analysis
    )):
        return []
    paths = []
    seen = set()
    for chunk in chunks:
        for analysis in chunk.page_analysis:
            if not analysis.rendered_image_path:
                continue
            if not (analysis.needs_vlm or _question_wants_visuals(question)):
                continue
            if analysis.rendered_image_path in seen:
                continue
            if not Path(analysis.rendered_image_path).exists():
                continue
            seen.add(analysis.rendered_image_path)
            paths.append(analysis.rendered_image_path)
            if len(paths) >= VISUAL_ANSWER_MAX_IMAGES:
                return paths
    return paths


def answer_question(question: Question, chunks: list[Chunk], model: str | None = None,
                    verify: bool = True, generator: Callable | None = None,
                    web_sources: list[WebSource] | None = None,
                    visual_generator: Callable | None = None) -> Answer:
    if generator is None:
        from llm.llm_connection import generate_json
        generator = generate_json
    web_sources = web_sources or []
    context = _context(chunks, web_sources)
    prompt = f"""You are a rigorous commercial real-estate document analyst.
Answer only from the supplied source excerpts. Never fill gaps with general knowledge.
For lookup mode, extract the answer directly and concisely. For synthesis mode, combine only supported facts and clearly label analytical judgments.
If the supplied sources do not answer all requested parts, say exactly what is missing. Put supporting SOURCE_ID values only in citation_ids. Do not include SOURCE_ID markers or IDs in the answer prose.

QUESTION ID: {question.id}
SECTION: {question.section}
ANSWER MODE: {question.answer_mode}
QUESTION: {question.text}

SOURCES:
{context}
"""
    image_paths = _visual_image_paths(question, chunks)
    if image_paths:
        if visual_generator is None:
            from llm.llm_connection import generate_json_with_images
            visual_generator = generate_json_with_images
        prompt += f"""

RENDERED PAGE IMAGES:
{chr(10).join(f'- {path}' for path in image_paths)}

Use the rendered page images only as visual evidence for the supplied source pages. Still cite the SOURCE_ID values from the text sources in citation_ids.
"""
        raw = json.loads(visual_generator(prompt, ANSWER_SCHEMA, image_paths, model=model))
    else:
        raw = json.loads(generator(prompt, ANSWER_SCHEMA, model=model))
    by_id = {c.id: c for c in chunks}
    cited = [by_id[cid] for cid in raw["citation_ids"] if cid in by_id]
    web_by_id = {source.id: source for source in web_sources}
    cited_web = [web_by_id[cid] for cid in raw["citation_ids"] if cid in web_by_id]
    verification = {}
    if verify and raw["status"] != "not_found":
        verify_prompt = f"""Reverse-check this proposed answer against the source excerpts. Flag unsupported claims, contradictions, or missing qualifications. If unsupported, return a corrected answer using only the sources; otherwise repeat the original answer in corrected_answer. Do not include SOURCE_ID markers or source IDs in corrected_answer.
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
    cleaned_answer, inline_ids = strip_inline_source_ids(raw["answer"])
    valid_ids = set(by_id) | set(web_by_id)
    source_ids = list(dict.fromkeys(
        source_id for source_id in [*raw["citation_ids"], *inline_ids]
        if source_id in valid_ids
    ))
    return Answer(question.id, question.text, question.answer_mode, cleaned_answer,
                  raw["status"], raw["confidence"], citations, raw["caveats"],
                  verification, source_ids)
