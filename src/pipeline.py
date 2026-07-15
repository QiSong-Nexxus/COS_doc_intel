from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from .ingest import ingest_directory
from .outline import parse_outline
from .retrieval import RetrievalConfig, Retriever
from .summarization import summarize_chunks
from .web_collection import LinkedWebsiteCollector, WebCollector, collect_web_sources


def _write_jsonl(path: Path, records) -> None:
    with path.open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")


def build_index(data_dir: str | Path, output_dir: str | Path,
                max_tokens: int = 400, overlap_tokens: int = 50,
                llm_summaries: bool = False, model: str | None = None,
                summary_generator=None):
    output = Path(output_dir); output.mkdir(parents=True, exist_ok=True)
    chunks, errors = ingest_directory(
        data_dir, max_tokens=max_tokens, overlap_tokens=overlap_tokens,
    )
    if llm_summaries:
        errors.extend(summarize_chunks(chunks, model=model, generator=summary_generator))
    _write_jsonl(output / "chunks.jsonl", (chunk.to_dict() for chunk in chunks))
    (output / "ingestion_errors.json").write_text(json.dumps(errors, indent=2), encoding="utf-8")
    return chunks, errors


def load_index(path: str | Path):
    from .models import Chunk, SourceRegion
    chunks = []
    with Path(path).open(encoding="utf-8") as handle:
        for line in handle:
            item = json.loads(line)
            item["regions"] = [SourceRegion(**r) for r in item.get("regions", [])]
            chunks.append(Chunk(**item))
    return chunks


def run(data_dir: str | Path, outline_path: str | Path, output_dir: str | Path,
        question_ids: set[str] | None = None, top_k: int = 8, model: str | None = None,
        verify: bool = True, rebuild: bool = False,
        llm_summaries: bool = False,
        retrieval_config: RetrievalConfig | None = None,
        web_collector: WebCollector | None = None,
        chunk_tokens: int = 400, chunk_overlap: int = 50) -> list[dict]:
    # Keep ingestion/index inspection usable even when the optional LLM SDK is
    # not installed. Only the answering path needs this import.
    from .answering import answer_question

    output = Path(output_dir); cache = output / "chunks.jsonl"
    chunks, errors = build_index(data_dir, output, max_tokens=chunk_tokens,
                                 overlap_tokens=chunk_overlap,
                                 llm_summaries=llm_summaries, model=model) \
        if rebuild or not cache.exists() else (load_index(cache), [])
    # An existing index may predate LLM summaries. Fill only missing values and
    # persist the upgraded cache without repeating completed summary calls.
    if llm_summaries and any(chunk.llm_summary is None for chunk in chunks):
        errors.extend(summarize_chunks(chunks, model=model))
        _write_jsonl(cache, (chunk.to_dict() for chunk in chunks))
        (output / "ingestion_errors.json").write_text(
            json.dumps(errors, indent=2), encoding="utf-8")
    questions = parse_outline(outline_path)
    if question_ids: questions = [q for q in questions if q.id in question_ids]
    retriever = Retriever(chunks, retrieval_config)
    web_collector = web_collector or LinkedWebsiteCollector()
    answers = []
    for question in questions:
        sources = [chunk for chunk, score in retriever.search(question, top_k)]
        try:
            web_sources = collect_web_sources(question, web_collector)
            answer = answer_question(
                question, sources, model=model, verify=verify,
                web_sources=web_sources,
            ).to_dict()
        except Exception as exc:
            answer = {"question_id": question.id, "question": question.text,
                      "answer_mode": question.answer_mode, "answer": "",
                      "status": "error", "confidence": "low", "citations": [],
                      "caveats": [str(exc)], "verification": {}}
        answers.append(answer)
        _write_jsonl(output / "answers.jsonl", answers)
    (output / "answers.json").write_text(json.dumps(answers, indent=2, ensure_ascii=False), encoding="utf-8")
    return answers
