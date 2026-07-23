from __future__ import annotations

import argparse
from pathlib import Path

from .ingest import ingest_directory
from .outline import parse_outline
from .pipeline import build_index, run
from .retrieval import RetrievalConfig


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Answer outline questions from a project data room.")
    p.add_argument("--data", default="data/sample_project")
    p.add_argument("--outline", default="doc/outline_v1.md")
    p.add_argument("--output", default="output")
    p.add_argument("--question", action="append", help="Question ID; repeat for several. Default: all 164.")
    p.add_argument("--top-k", type=int, default=8)
    p.add_argument("--chunk-tokens", type=int, default=400,
                   help="Maximum tokens per chunk (default: 400).")
    p.add_argument("--chunk-overlap", type=int, default=50,
                   help="Target overlap between adjacent chunks (default: 50).")
    p.add_argument("--model", help="Override GEMINI_MODEL")
    p.add_argument("--no-verify", action="store_true", help="Skip the second LLM source-consistency pass.")
    p.add_argument("--rebuild", action="store_true", help="Rebuild the cached chunk index.")
    p.add_argument("--index-only", action="store_true",
                   help="Ingest documents without answering questions.")
    p.add_argument("--llm-summaries", action="store_true",
                   help="Generate and cache an additional LLM summary for each chunk.")
    p.add_argument("--visual-summaries", action="store_true",
                   help="Generate and cache VLM summaries for pages flagged as visual.")
    p.add_argument("--retrieval", choices=("hybrid", "bm25", "semantic"),
                   default="hybrid", help="Chunk retrieval strategy (default: hybrid).")
    p.add_argument("--embedding-provider", default="sentence-transformers")
    p.add_argument("--embedding-model", default="all-MiniLM-L6-v2")
    p.add_argument("--vector-store", default="chroma")
    p.add_argument("--vector-store-path",
                   help="Persistent vector DB path (default: OUTPUT/vector_store).")
    p.add_argument("--bm25-weight", type=float, default=0.5)
    p.add_argument("--semantic-weight", type=float, default=0.5)
    p.add_argument("--list-questions", action="store_true")
    return p


def main() -> None:
    args = parser().parse_args()
    if args.list_questions:
        for q in parse_outline(args.outline): print(f"{q.id}\t{q.answer_mode}\t{q.text}")
        return
    if args.index_only:
        chunks, errors = build_index(args.data, args.output,
                                     max_tokens=args.chunk_tokens,
                                     overlap_tokens=args.chunk_overlap,
                                     llm_summaries=args.llm_summaries,
                                     visual_summaries=args.visual_summaries,
                                     model=args.model)
        print(f"Indexed {len(chunks)} chunks; {len(errors)} document errors. Output: {Path(args.output).resolve()}")
        return
    answers = run(
        args.data, args.outline, args.output,
        question_ids=set(args.question or []), top_k=args.top_k, model=args.model,
        verify=not args.no_verify, rebuild=args.rebuild,
        llm_summaries=args.llm_summaries,
        visual_summaries=args.visual_summaries,
        chunk_tokens=args.chunk_tokens, chunk_overlap=args.chunk_overlap,
        retrieval_config=RetrievalConfig(
            mode=args.retrieval,
            embedding_provider=args.embedding_provider,
            embedding_model=args.embedding_model,
            vector_store_provider=args.vector_store,
            vector_store_path=args.vector_store_path or Path(args.output) / "vector_store",
            bm25_weight=args.bm25_weight,
            semantic_weight=args.semantic_weight,
        ),
    )
    print(f"Wrote {len(answers)} answers to {Path(args.output).resolve()}")


if __name__ == "__main__":
    main()
