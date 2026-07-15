from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Protocol, Sequence

from .models import Chunk


class EmbeddingProvider(Protocol):
    """Adapter boundary for local or paid embedding APIs."""

    @property
    def model_id(self) -> str: ...

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]: ...

    def embed_query(self, text: str) -> list[float]: ...


class VectorStore(Protocol):
    """Adapter boundary for local or cloud vector databases."""

    def prepare_sync(self, chunks: Sequence[Chunk]) -> list[Chunk]: ...

    def upsert(self, chunks: Sequence[Chunk], embeddings: Sequence[Sequence[float]]) -> None: ...

    def search(self, embedding: Sequence[float], limit: int) -> list[tuple[str, float]]: ...


class SentenceTransformerEmbeddings:
    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as exc:
            raise RuntimeError(
                "Hybrid retrieval requires sentence-transformers. "
                "Install the dependencies in requirements.txt."
            ) from exc
        self._model_name = model_name
        self._model = SentenceTransformer(model_name)

    @property
    def model_id(self) -> str:
        return self._model_name

    def _embed(self, texts: Sequence[str]) -> list[list[float]]:
        values = self._model.encode(
            list(texts), normalize_embeddings=True, show_progress_bar=False,
        )
        return values.tolist()

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        return self._embed(texts)

    def embed_query(self, text: str) -> list[float]:
        return self._embed([text])[0]


class ChromaVectorStore:
    def __init__(self, path: str | Path, embedding_model_id: str):
        try:
            import chromadb
        except ImportError as exc:
            raise RuntimeError(
                "Hybrid retrieval requires chromadb. "
                "Install the dependencies in requirements.txt."
            ) from exc
        suffix = hashlib.sha1(embedding_model_id.encode()).hexdigest()[:10]
        client = chromadb.PersistentClient(path=str(Path(path)))
        self._collection = client.get_or_create_collection(
            name=f"document_chunks_{suffix}",
            metadata={"hnsw:space": "cosine", "embedding_model": embedding_model_id},
        )

    def prepare_sync(self, chunks: Sequence[Chunk]) -> list[Chunk]:
        """Remove stale records and return only new or content-changed chunks."""
        desired = {chunk.id for chunk in chunks}
        records = self._collection.get(include=["metadatas"])
        stored_hashes = {
            chunk_id: (metadata or {}).get("content_hash")
            for chunk_id, metadata in zip(records["ids"], records["metadatas"])
        }
        stale = list(set(stored_hashes) - desired)
        if stale:
            self._collection.delete(ids=stale)
        return [
            chunk for chunk in chunks
            if stored_hashes.get(chunk.id) != content_hash(chunk)
        ]

    def upsert(self, chunks: Sequence[Chunk], embeddings: Sequence[Sequence[float]]) -> None:
        if not chunks:
            return
        self._collection.upsert(
            ids=[chunk.id for chunk in chunks],
            embeddings=[list(value) for value in embeddings],
            documents=[semantic_text(chunk) for chunk in chunks],
            metadatas=[{
                "document": chunk.document,
                "content_hash": content_hash(chunk),
            } for chunk in chunks],
        )

    def search(self, embedding: Sequence[float], limit: int) -> list[tuple[str, float]]:
        if self._collection.count() == 0 or limit <= 0:
            return []
        result = self._collection.query(
            query_embeddings=[list(embedding)],
            n_results=min(limit, self._collection.count()),
            include=["distances"],
        )
        ids = result["ids"][0]
        distances = result["distances"][0]
        return [(chunk_id, 1.0 - distance) for chunk_id, distance in zip(ids, distances)]


def semantic_text(chunk: Chunk) -> str:
    return "\n".join(filter(None, (
        " ".join(chunk.headings), chunk.llm_summary, chunk.summary, chunk.content,
    )))


def content_hash(chunk: Chunk) -> str:
    """Hash the exact chunk text used to create its embedding."""
    return hashlib.sha256(semantic_text(chunk).encode("utf-8")).hexdigest()


def create_embedding_provider(provider: str, model: str) -> EmbeddingProvider:
    if provider == "sentence-transformers":
        return SentenceTransformerEmbeddings(model)
    raise ValueError(f"Unknown embedding provider: {provider}")


def create_vector_store(provider: str, path: str | Path,
                        embedding_model_id: str) -> VectorStore:
    if provider == "chroma":
        return ChromaVectorStore(path, embedding_model_id)
    raise ValueError(f"Unknown vector store provider: {provider}")
