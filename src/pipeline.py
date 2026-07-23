from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from .ingest import ingest_directory
from .outline import parse_outline
from .retrieval import RetrievalConfig, Retriever
from .summarization import summarize_chunks
from .visual_summarization import summarize_visual_pages
from .web_collection import (GoogleSearchCollector, WebCollector,
                             answer_web_search_question)


def _write_jsonl(path: Path, records) -> None:
    with path.open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")


def build_index(data_dir: str | Path, output_dir: str | Path,
                max_tokens: int = 400, overlap_tokens: int = 50,
                llm_summaries: bool = False, model: str | None = None,
                summary_generator=None, visual_summaries: bool = False,
                visual_summary_generator=None):
    output = Path(output_dir); output.mkdir(parents=True, exist_ok=True)
    chunks, errors = ingest_directory(
        data_dir, max_tokens=max_tokens, overlap_tokens=overlap_tokens,
        image_output_dir=output / "page_images",
    )
    if llm_summaries:
        errors.extend(summarize_chunks(chunks, model=model, generator=summary_generator))
    if visual_summaries:
        errors.extend(summarize_visual_pages(
            chunks, model=model, generator=visual_summary_generator,
        ))
    _write_jsonl(output / "chunks.jsonl", (chunk.to_dict() for chunk in chunks))
    (output / "ingestion_errors.json").write_text(json.dumps(errors, indent=2), encoding="utf-8")
    return chunks, errors


def load_index(path: str | Path):
    from .models import Chunk, PageAnalysis, SourceRegion
    chunks = []
    with Path(path).open(encoding="utf-8") as handle:
        for line in handle:
            item = json.loads(line)
            item["regions"] = [SourceRegion(**r) for r in item.get("regions", [])]
            item["page_analysis"] = [
                PageAnalysis(**analysis)
                for analysis in item.get("page_analysis", [])
            ]
            chunks.append(Chunk(**item))
    return chunks


def run(data_dir: str | Path, outline_path: str | Path, output_dir: str | Path,
        question_ids: set[str] | None = None, top_k: int = 8, model: str | None = None,
        verify: bool = True, rebuild: bool = False,
        llm_summaries: bool = False,
        visual_summaries: bool = False,
        retrieval_config: RetrievalConfig | None = None,
        web_collector: WebCollector | None = None,
        chunk_tokens: int = 400, chunk_overlap: int = 50) -> list[dict]:
    # Keep ingestion/index inspection usable even when the optional LLM SDK is
    # not installed. Only the answering path needs this import.
    from .answering import answer_question

    output = Path(output_dir); cache = output / "chunks.jsonl"
    chunks, errors = build_index(data_dir, output, max_tokens=chunk_tokens,
                                 overlap_tokens=chunk_overlap,
                                 llm_summaries=llm_summaries,
                                 visual_summaries=visual_summaries,
                                 model=model) \
        if rebuild or not cache.exists() else (load_index(cache), [])
    # An existing index may predate LLM summaries. Fill only missing values and
    # persist the upgraded cache without repeating completed summary calls.
    if llm_summaries and any(chunk.llm_summary is None for chunk in chunks):
        errors.extend(summarize_chunks(chunks, model=model))
        _write_jsonl(cache, (chunk.to_dict() for chunk in chunks))
        (output / "ingestion_errors.json").write_text(
            json.dumps(errors, indent=2), encoding="utf-8")
    if visual_summaries and any(
        analysis.needs_vlm
        and analysis.visual_summary_status not in {"success", "cached"}
        for chunk in chunks
        for analysis in chunk.page_analysis
    ):
        errors.extend(summarize_visual_pages(chunks, model=model))
        _write_jsonl(cache, (chunk.to_dict() for chunk in chunks))
        (output / "ingestion_errors.json").write_text(
            json.dumps(errors, indent=2), encoding="utf-8")
    questions = parse_outline(outline_path)
    if question_ids: questions = [q for q in questions if q.id in question_ids]
    retriever = Retriever(chunks, retrieval_config)
    web_collector = web_collector or GoogleSearchCollector(model=model)
    answers = []
    for question in questions:
        sources = [chunk for chunk, score in retriever.search(question, top_k)]
        try:
            if question.data_source == "web search":
                answer = answer_web_search_question(
                    question, sources, collector=web_collector, model=model,
                ).to_dict()
            else:
                answer = answer_question(
                    question, sources, model=model, verify=verify,
                ).to_dict()
        except Exception as exc:
            answer = {"question_id": question.id, "question": question.text,
                      "answer_mode": question.answer_mode, "answer": "",
                      "status": "error", "confidence": "low", "source_ids": [], "citations": [],
                      "caveats": [str(exc)], "verification": {}}
        answers.append(answer)
        _write_jsonl(output / "answers.jsonl", answers)
    (output / "answers.json").write_text(json.dumps(answers, indent=2, ensure_ascii=False), encoding="utf-8")
    return answers
