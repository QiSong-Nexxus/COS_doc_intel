from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

from .models import Chunk, Question
from .semantic import (EmbeddingProvider, VectorStore, create_embedding_provider,
                       create_vector_store, semantic_text)

TOKEN_RE = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_.%/-]*")
STOP = set("a an and are as at be by does for from has have how if in is it of on or that the their this to was what when where which who with".split())

SECTION_HINTS = {
    1: ("01_Project Overview",), 2: ("02_Regional & Economic",),
    3: ("03_Jurisdictional", "09_Declaration and REA"),
    4: ("04_Site Conditions & Constraints",), 5: ("05_Environmental",),
    6: ("06_Utilities",), 7: ("06_Utilities",), 8: ("06_Utilities",),
    9: ("06_Utilities",), 10: ("04_Site Conditions & Constraints",),
    11: ("07_Estimates",), 12: ("08_Schedules",),
    13: (), 14: ("01_Project Overview", "04_Site Conditions & Constraints"),
    15: ("06_Utilities", "07_Estimates"), 16: (),
}


@dataclass(slots=True)
class RetrievalConfig:
    mode: str = "hybrid"
    embedding_provider: str = "sentence-transformers"
    embedding_model: str = "all-MiniLM-L6-v2"
    vector_store_provider: str = "chroma"
    vector_store_path: str | Path = "output/vector_store"
    bm25_weight: float = 0.5
    semantic_weight: float = 0.5
    candidate_multiplier: int = 4


def tokenize(text: str) -> list[str]:
    return [t.lower() for t in TOKEN_RE.findall(text) if t.lower() not in STOP and len(t) > 1]


class Retriever:
    """Hybrid BM25 and semantic retriever with pluggable provider adapters."""

    def __init__(self, chunks: list[Chunk], config: RetrievalConfig | None = None,
                 embedder: EmbeddingProvider | None = None,
                 vector_store: VectorStore | None = None):
        self.chunks = chunks
        self.by_id = {chunk.id: chunk for chunk in chunks}
        self.config = config or RetrievalConfig()
        if self.config.mode not in {"hybrid", "bm25", "semantic"}:
            raise ValueError(f"Unknown retrieval mode: {self.config.mode}")
        self.tf = [Counter(tokenize(semantic_text(chunk))) for chunk in chunks]
        self.df: Counter[str] = Counter()
        for terms in self.tf:
            self.df.update(terms.keys())
        self.avg_len = sum(sum(x.values()) for x in self.tf) / max(len(self.tf), 1)
        self.embedder = None
        self.vector_store = None
        if self.config.mode in {"hybrid", "semantic"}:
            self.embedder = embedder or create_embedding_provider(
                self.config.embedding_provider, self.config.embedding_model,
            )
            self.vector_store = vector_store or create_vector_store(
                self.config.vector_store_provider, self.config.vector_store_path,
                self.embedder.model_id,
            )
            pending = self.vector_store.prepare_sync(chunks)
            if pending:
                embeddings = self.embedder.embed_documents(
                    [semantic_text(chunk) for chunk in pending]
                )
                self.vector_store.upsert(pending, embeddings)

    def _bm25(self, question: Question, limit: int) -> list[tuple[str, float]]:
        query = Counter(tokenize(question.text + " " + question.section))
        hints = SECTION_HINTS.get(question.section_number, ())
        scores = []
        n = len(self.chunks)
        for chunk, terms in zip(self.chunks, self.tf):
            length = sum(terms.values())
            score = 0.0
            for term, qf in query.items():
                if not terms[term]:
                    continue
                idf = math.log(1 + (n - self.df[term] + 0.5) / (self.df[term] + 0.5))
                denom = terms[term] + 1.5 * (1 - 0.75 + 0.75 * length / max(self.avg_len, 1))
                score += idf * terms[term] * 2.5 / denom * (1 + math.log(qf))
            if any(chunk.category.startswith(h) for h in hints):
                score *= 1.8
            if score > 0:
                scores.append((chunk.id, score))
        return sorted(scores, key=lambda pair: pair[1], reverse=True)[:limit]

    def _semantic(self, question: Question, limit: int) -> list[tuple[str, float]]:
        assert self.embedder is not None and self.vector_store is not None
        query = f"{question.section}\n{question.text}"
        return self.vector_store.search(self.embedder.embed_query(query), limit)

    def search(self, question: Question, limit: int = 8) -> list[tuple[Chunk, float]]:
        candidates = max(limit * self.config.candidate_multiplier, limit)
        bm25 = self._bm25(question, candidates) if self.config.mode != "semantic" else []
        semantic = self._semantic(question, candidates) if self.config.mode != "bm25" else []
        if self.config.mode == "bm25":
            ranked = bm25
        elif self.config.mode == "semantic":
            ranked = semantic
        else:
            # Weighted reciprocal-rank fusion is stable across incomparable
            # BM25 and cosine-similarity score scales.
            fused: defaultdict[str, float] = defaultdict(float)
            for rank, (chunk_id, _) in enumerate(bm25, start=1):
                fused[chunk_id] += self.config.bm25_weight / (60 + rank)
            for rank, (chunk_id, _) in enumerate(semantic, start=1):
                fused[chunk_id] += self.config.semantic_weight / (60 + rank)
            ranked = sorted(fused.items(), key=lambda pair: pair[1], reverse=True)
        return [(self.by_id[chunk_id], score) for chunk_id, score in ranked[:limit]]
