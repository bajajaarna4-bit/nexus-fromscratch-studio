import math
from dataclasses import dataclass
from typing import Any


def _cosine(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b, strict=False))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na > 0 and nb > 0 else 0.0


@dataclass
class CachedAnswer:
    workspace_id: str
    query: str
    embedding: list[float]
    response_payload: dict[str, Any]


class SemanticAnswerCache:
    """Embedding-indexed verified answer cache with workspace-level invalidation."""

    def __init__(self, similarity_threshold: float = 0.96) -> None:
        self.threshold = similarity_threshold
        self._entries: dict[str, list[CachedAnswer]] = {}

    def lookup(self, workspace_id: str, query_embedding: list[float]) -> dict[str, Any] | None:
        for entry in self._entries.get(workspace_id, []):
            if _cosine(query_embedding, entry.embedding) >= self.threshold:
                return entry.response_payload
        return None

    def store(
        self,
        workspace_id: str,
        query: str,
        query_embedding: list[float],
        response_payload: dict[str, Any],
    ) -> None:
        self._entries.setdefault(workspace_id, []).append(
            CachedAnswer(
                workspace_id=workspace_id,
                query=query,
                embedding=query_embedding,
                response_payload=response_payload,
            )
        )

    def invalidate_workspace(self, workspace_id: str) -> int:
        count = len(self._entries.get(workspace_id, []))
        self._entries.pop(workspace_id, None)
        return count
