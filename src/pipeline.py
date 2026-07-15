from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from .ingest import ingest_directory
from .outline import parse_outline
from .retrieval import Retriever


def _write_jsonl(path: Path, records) -> None:
    with path.open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")


def build_index(data_dir: str | Path, output_dir: str | Path, max_chars: int = 5000):
    output = Path(output_dir); output.mkdir(parents=True, exist_ok=True)
    chunks, errors = ingest_directory(data_dir, max_chars=max_chars)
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
        verify: bool = True, rebuild: bool = False) -> list[dict]:
    # Keep ingestion/index inspection usable even when the optional LLM SDK is
    # not installed. Only the answering path needs this import.
    from .answering import answer_question

    output = Path(output_dir); cache = output / "chunks.jsonl"
    chunks, errors = build_index(data_dir, output) if rebuild or not cache.exists() else (load_index(cache), [])
    questions = parse_outline(outline_path)
    if question_ids: questions = [q for q in questions if q.id in question_ids]
    retriever = Retriever(chunks)
    answers = []
    for question in questions:
        sources = [chunk for chunk, score in retriever.search(question, top_k)]
        try:
            answer = answer_question(question, sources, model=model, verify=verify).to_dict()
        except Exception as exc:
            answer = {"question_id": question.id, "question": question.text,
                      "answer_mode": question.answer_mode, "answer": "",
                      "status": "error", "confidence": "low", "citations": [],
                      "caveats": [str(exc)], "verification": {}}
        answers.append(answer)
        _write_jsonl(output / "answers.jsonl", answers)
    (output / "answers.json").write_text(json.dumps(answers, indent=2, ensure_ascii=False), encoding="utf-8")
    return answers
