from __future__ import annotations

import os
import re
from typing import Callable

from .models import Chunk, PageAnalysis, SourceRegion

TOKEN_RE = re.compile(r"\w+(?:[./%'-]\w+)*|[^\w\s]", re.UNICODE)


def _int_env(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, str(default)))
    except ValueError:
        return default


VISUAL_SUMMARY_MAX_PAGES = _int_env("VISUAL_SUMMARY_MAX_PAGES", 50)


def _token_count(text: str) -> int:
    return len(TOKEN_RE.findall(text))


def _has_visual_summary(chunk: Chunk, page: int) -> bool:
    return any(
        region.page == page and region.kind == "visual_summary"
        for region in chunk.regions
    )


def _page_text_context(chunk: Chunk, page: int, max_chars: int = 5000) -> str:
    parts = [
        f"[{region.kind}] {region.text}"
        for region in chunk.regions
        if region.page == page and region.kind != "visual_summary"
    ]
    text = "\n".join(parts).strip()
    return text[:max_chars] if text else "No extracted text was available for this page."


def _prompt(chunk: Chunk, analysis: PageAnalysis) -> str:
    signals = ", ".join(analysis.signals[:12]) or "none"
    kinds = ", ".join(analysis.page_kinds) or "unknown"
    return f"""You are analyzing one rendered page from a commercial real-estate diligence document.
Write a concise, source-grounded visual summary for downstream retrieval and answering.
Focus on visible site plans, maps, diagrams, aerials, charts, legends, tables, labels, constraints, utility details, capacities, dates, and other diligence-relevant facts.
Do not invent details that are not visible. If the page is unreadable or purely decorative, say so.

DOCUMENT: {chunk.document}
PAGE: {analysis.page}
CHUNK HEADINGS: {' > '.join(chunk.headings)}
PAGE KINDS: {kinds}
PAGE SIGNALS: {signals}

EXTRACTED TEXT / OCR CONTEXT:
{_page_text_context(chunk, analysis.page)}
"""


def summarize_visual_pages(
    chunks: list[Chunk],
    model: str | None = None,
    generator: Callable[[str, list[str], str | None], str] | None = None,
) -> list[dict]:
    """Generate VLM summaries for rendered pages flagged as needing VLM."""
    if generator is None:
        from llm.llm_connection import generate_with_images
        generator = generate_with_images
    errors: list[dict] = []
    processed = 0
    for chunk in chunks:
        for analysis in chunk.page_analysis:
            if not analysis.needs_vlm:
                continue
            if _has_visual_summary(chunk, analysis.page):
                analysis.visual_summary_status = "cached"
                continue
            if not analysis.rendered_image_path:
                analysis.visual_summary_status = "image_missing"
                analysis.visual_summary_error = "No rendered page image path is available."
                errors.append({
                    "document": chunk.document,
                    "page": analysis.page,
                    "error": analysis.visual_summary_error,
                })
                continue
            if processed >= VISUAL_SUMMARY_MAX_PAGES:
                analysis.visual_summary_status = "skipped_limit"
                continue
            try:
                summary = generator(
                    _prompt(chunk, analysis),
                    [analysis.rendered_image_path],
                    model,
                ).strip()
            except Exception as exc:
                analysis.visual_summary_status = "failed"
                analysis.visual_summary_error = str(exc)
                errors.append({
                    "document": chunk.document,
                    "page": analysis.page,
                    "error": str(exc),
                })
                continue
            if not summary:
                analysis.visual_summary_status = "no_text"
                continue
            text = f"VISUAL SUMMARY PAGE {analysis.page}:\n{summary}"
            chunk.regions.append(SourceRegion(analysis.page, None, text, "visual_summary"))
            chunk.content = "\n".join(filter(None, (chunk.content, text)))
            chunk.summary = chunk.summary or text[:600]
            chunk.token_count = _token_count(chunk.content)
            analysis.visual_summary_status = "success"
            analysis.visual_summary_model = model or os.environ.get("GEMINI_VISION_MODEL", "")
            processed += 1
    return errors
