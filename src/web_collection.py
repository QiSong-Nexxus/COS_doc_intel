from __future__ import annotations

import hashlib
import os
from collections import defaultdict
from dataclasses import dataclass
from typing import Any, Protocol

from .models import Answer, Chunk, Question, WebSource

DEFAULT_GOOGLE_SEARCH_MODEL = "gemini-2.5-flash"


class WebCollector(Protocol):
    def collect(
        self, question: Question, context_chunks: list[Chunk] | None = None
    ) -> list[WebSource]: ...


@dataclass(slots=True)
class GroundedSearchResult:
    answer: str
    sources: list[WebSource]
    citations: list[dict[str, Any]]
    queries: list[str]
    support_count: int


def _value(obj: Any, *names: str, default: Any = None) -> Any:
    for name in names:
        if isinstance(obj, dict) and name in obj:
            return obj[name]
        if hasattr(obj, name):
            return getattr(obj, name)
    return default


def _source_id(uri: str, title: str, index: int) -> str:
    key = uri or f"{title}:{index}"
    return "web:" + hashlib.sha1(key.encode()).hexdigest()[:16]


def _summary_context(chunks: list[Chunk] | None, max_chars: int = 12000) -> str:
    if not chunks:
        return "No local summary context was provided."
    parts: list[str] = []
    used = 0
    for chunk in chunks:
        summary = (chunk.llm_summary or chunk.summary or "").strip()
        if not summary:
            continue
        location = chunk.document
        if chunk.pages:
            location += f" pages {', '.join(str(page) for page in chunk.pages)}"
        label = f"- {location}: {summary}"
        remaining = max_chars - used
        if remaining <= 0:
            break
        if len(label) > remaining:
            label = label[:remaining].rstrip()
        parts.append(label)
        used += len(label)
    return "\n".join(parts) if parts else "No local summary context was provided."


def _grounding_metadata(response: Any) -> Any:
    candidates = _value(response, "candidates", default=[]) or []
    candidate = candidates[0] if candidates else None
    return _value(candidate, "grounding_metadata", "groundingMetadata")


def _grounding_chunks(metadata: Any) -> list[Any]:
    return _value(metadata, "grounding_chunks", "groundingChunks", default=[]) or []


def _grounding_supports(metadata: Any) -> list[Any]:
    return _value(metadata, "grounding_supports", "groundingSupports", default=[]) or []


def _web_search_queries(metadata: Any) -> list[str]:
    return list(_value(metadata, "web_search_queries", "webSearchQueries", default=[]) or [])


def _chunk_web(chunk: Any) -> Any:
    return _value(chunk, "web", default={}) or {}


def _citation_links(indices: list[int], chunks: list[Any]) -> list[str]:
    links: list[str] = []
    seen: set[str] = set()
    for index in indices:
        if index < 0 or index >= len(chunks):
            continue
        web = _chunk_web(chunks[index])
        uri = _value(web, "uri", default="")
        if not uri or uri in seen:
            continue
        seen.add(uri)
        links.append(f"[{index + 1}]({uri})")
    return links


def _add_inline_citations(text: str, metadata: Any) -> str:
    chunks = _grounding_chunks(metadata)
    supports = _grounding_supports(metadata)
    spans: list[tuple[int, str]] = []
    for support in supports:
        segment = _value(support, "segment", default={}) or {}
        end_index = _value(segment, "end_index", "endIndex")
        indices = _value(
            support, "grounding_chunk_indices", "groundingChunkIndices", default=[]
        ) or []
        if end_index is None:
            continue
        links = _citation_links(list(indices), chunks)
        if links:
            spans.append((int(end_index), ", ".join(links)))
    for end_index, citation in sorted(spans, key=lambda item: item[0], reverse=True):
        end_index = max(0, min(end_index, len(text)))
        prefix = "" if end_index > 0 and text[end_index - 1].isspace() else " "
        text = text[:end_index] + prefix + citation + text[end_index:]
    return text


def _sources_from_metadata(metadata: Any) -> tuple[list[WebSource], dict[int, str]]:
    sources: list[WebSource] = []
    ids_by_index: dict[int, str] = {}
    for index, chunk in enumerate(_grounding_chunks(metadata)):
        web = _chunk_web(chunk)
        uri = _value(web, "uri", default="") or ""
        title = _value(web, "title", default="") or uri or f"Web result {index + 1}"
        source_id = _source_id(uri, title, index)
        ids_by_index[index] = source_id
        sources.append(WebSource(source_id, title, uri, "Grounded Google Search result."))
    return sources, ids_by_index


def _segment_excerpts(metadata: Any) -> dict[int, str]:
    excerpts: dict[int, list[str]] = defaultdict(list)
    for support in _grounding_supports(metadata):
        segment = _value(support, "segment", default={}) or {}
        text = (_value(segment, "text", default="") or "").strip()
        if not text:
            continue
        indices = _value(
            support, "grounding_chunk_indices", "groundingChunkIndices", default=[]
        ) or []
        for index in indices:
            if text not in excerpts[index]:
                excerpts[index].append(text)
    return {index: " ".join(parts)[:600] for index, parts in excerpts.items()}


class GoogleSearchCollector:
    """Answer web-routed questions using Gemini's Google Search grounding tool."""

    def __init__(self, model: str | None = None):
        self.model = model

    def _resolve_model(self, model: str | None = None) -> str:
        return (
            os.environ.get("GEMINI_SEARCH_MODEL")
            or model
            or self.model
            or os.environ.get("GEMINI_MODEL")
            or DEFAULT_GOOGLE_SEARCH_MODEL
        )

    def _prompt(self, question: Question, context_chunks: list[Chunk] | None) -> str:
        return f"""You are a rigorous commercial real-estate research analyst.
Use Google Search to answer the outline question below. Use the local summaries
only to disambiguate the project, site, geography, utility, or jurisdiction. Do
not cite or rely on the local summaries as evidence. Ground factual claims in
public web results returned by Google Search. Be concise, and include enough
specifics to answer every part of the question.

OUTLINE QUESTION ID: {question.id}
SECTION: {question.section}
ANSWER MODE: {question.answer_mode}
QUESTION TO SEARCH: {question.text}

LOCAL SUMMARY CONTEXT:
{_summary_context(context_chunks)}
"""

    def search(
        self, question: Question, context_chunks: list[Chunk] | None = None,
        model: str | None = None,
    ) -> GroundedSearchResult:
        from google.genai import types
        from llm.llm_connection import get_client

        client = get_client()
        response = client.models.generate_content(
            model=self._resolve_model(model),
            contents=self._prompt(question, context_chunks),
            config=types.GenerateContentConfig(
                tools=[types.Tool(google_search=types.GoogleSearch())],
            ),
        )
        if response.text is None:
            raise ValueError("Gemini returned an empty Google Search response")
        metadata = _grounding_metadata(response)
        answer = _add_inline_citations(response.text.strip(), metadata)
        sources, ids_by_index = _sources_from_metadata(metadata)
        excerpts = _segment_excerpts(metadata)
        citations = []
        for index, source in enumerate(sources):
            citations.append({
                "source_id": source.id,
                "source_type": "web",
                "title": source.title,
                "url": source.url,
                "excerpt": excerpts.get(index, answer[:600]),
            })
            source.content = excerpts.get(index, answer)
        cited_ids = set()
        for support in _grounding_supports(metadata):
            for index in _value(
                support, "grounding_chunk_indices", "groundingChunkIndices",
                default=[],
            ) or []:
                if index in ids_by_index:
                    cited_ids.add(ids_by_index[index])
        ordered_sources = [
            source for source in sources if not cited_ids or source.id in cited_ids
        ]
        return GroundedSearchResult(
            answer=answer,
            sources=ordered_sources,
            citations=[
                citation for citation in citations
                if not cited_ids or citation["source_id"] in cited_ids
            ],
            queries=_web_search_queries(metadata),
            support_count=len(_grounding_supports(metadata)),
        )

    def collect(
        self, question: Question, context_chunks: list[Chunk] | None = None
    ) -> list[WebSource]:
        return self.search(question, context_chunks).sources


def collect_web_sources(
    question: Question, collector: WebCollector,
    context_chunks: list[Chunk] | None = None,
) -> list[WebSource]:
    """Collect Google Search evidence only for questions routed to web search."""
    if question.data_source != "web search":
        return []
    return collector.collect(question, context_chunks)


def answer_web_search_question(
    question: Question, context_chunks: list[Chunk] | None = None,
    collector: WebCollector | None = None, model: str | None = None,
) -> Answer:
    """Answer a web-routed question directly from Gemini Google Search grounding."""
    if question.data_source != "web search":
        raise ValueError(f"Question {question.id} is not routed to web search")
    collector = collector or GoogleSearchCollector(model=model)
    if isinstance(collector, GoogleSearchCollector):
        result = collector.search(question, context_chunks, model=model)
    elif hasattr(collector, "search"):
        result = collector.search(question, context_chunks)
    else:
        sources = collector.collect(question, context_chunks)
        citations = [{
            "source_id": source.id,
            "source_type": "web",
            "title": source.title,
            "url": source.url,
            "excerpt": source.content[:600],
        } for source in sources]
        result = GroundedSearchResult(
            answer="\n\n".join(source.content for source in sources),
            sources=sources,
            citations=citations,
            queries=[],
            support_count=0,
        )
    caveats = []
    if not result.sources:
        caveats.append("No Google Search grounding sources were returned.")
    verification = {
        "web_search_queries": result.queries,
        "grounding_support_count": result.support_count,
    }
    return Answer(
        question.id,
        question.text,
        question.answer_mode,
        result.answer,
        "answered" if result.answer.strip() else "not_found",
        "high" if result.sources and result.support_count else "medium",
        result.citations,
        caveats,
        verification,
        [source.id for source in result.sources],
    )


# Backwards-compatible name for existing imports and external callers.
LinkedWebsiteCollector = GoogleSearchCollector
