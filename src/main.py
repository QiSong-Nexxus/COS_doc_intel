from __future__ import annotations

import argparse
from pathlib import Path

from .ingest import ingest_directory
from .outline import parse_outline
from .pipeline import build_index, run


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Answer outline questions from a project data room.")
    p.add_argument("--data", default="data/sample_project")
    p.add_argument("--outline", default="doc/outline_v1.md")
    p.add_argument("--output", default="output")
    p.add_argument("--question", action="append", help="Question ID; repeat for several. Default: all 164.")
    p.add_argument("--top-k", type=int, default=8)
    p.add_argument("--model", help="Override GEMINI_MODEL")
    p.add_argument("--no-verify", action="store_true", help="Skip the second LLM source-consistency pass.")
    p.add_argument("--rebuild", action="store_true", help="Rebuild the cached chunk index.")
    p.add_argument("--index-only", action="store_true", help="Ingest documents without calling the LLM.")
    p.add_argument("--list-questions", action="store_true")
    return p


def main() -> None:
    args = parser().parse_args()
    if args.list_questions:
        for q in parse_outline(args.outline): print(f"{q.id}\t{q.answer_mode}\t{q.text}")
        return
    if args.index_only:
        chunks, errors = build_index(args.data, args.output)
        print(f"Indexed {len(chunks)} chunks; {len(errors)} document errors. Output: {Path(args.output).resolve()}")
        return
    answers = run(args.data, args.outline, args.output, set(args.question or []),
                  args.top_k, args.model, not args.no_verify, args.rebuild)
    print(f"Wrote {len(answers)} answers to {Path(args.output).resolve()}")


if __name__ == "__main__":
    main()
