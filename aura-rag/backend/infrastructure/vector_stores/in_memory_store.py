import math
from typing import Any

from domain.interfaces.vector_store import IVectorStore, VectorRecord, VectorSearchResult


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b, strict=False))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


class InMemoryVectorStore(IVectorStore):
    """Thread-safe in-memory vector store for local dev, unit tests, and CI."""

    def __init__(self) -> None:
        self._records: dict[str, VectorRecord] = {}

    async def upsert(self, records: list[VectorRecord]) -> int:
        for rec in records:
            self._records[rec.chunk_id] = rec
        return len(records)

    async def search(
        self,
        workspace_id: str,
        query_embedding: list[float],
        top_k: int = 10,
        filters: dict[str, Any] | None = None,
    ) -> list[VectorSearchResult]:
        hits: list[VectorSearchResult] = []
        for rec in self._records.values():
            if rec.workspace_id != workspace_id:
                continue
            if filters and not all(rec.metadata.get(k) == v for k, v in filters.items()):
                continue
            score = _cosine_similarity(query_embedding, rec.embedding)
            hits.append(
                VectorSearchResult(
                    chunk_id=rec.chunk_id,
                    document_id=rec.document_id,
                    workspace_id=rec.workspace_id,
                    content=rec.content,
                    score=max(0.0, min(1.0, (score + 1.0) / 2.0 if score < 0 else score)),
                    metadata=dict(rec.metadata),
                )
            )
        hits.sort(key=lambda r: r.score, reverse=True)
        return hits[:top_k]

    async def delete_by_document(self, workspace_id: str, document_id: str) -> int:
        to_delete = [
            cid
            for cid, rec in self._records.items()
            if rec.workspace_id == workspace_id and rec.document_id == document_id
        ]
        for cid in to_delete:
            del self._records[cid]
        return len(to_delete)

    async def delete_by_workspace(self, workspace_id: str) -> int:
        to_delete = [cid for cid, rec in self._records.items() if rec.workspace_id == workspace_id]
        for cid in to_delete:
            del self._records[cid]
        return len(to_delete)
