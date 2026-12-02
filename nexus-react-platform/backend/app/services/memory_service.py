"""Multi-tier Memory System: Short-term scratchpad & Vector Long-term store."""

from __future__ import annotations
import math
import re
from typing import Any
from pydantic import BaseModel, Field


class MemoryRecord(BaseModel):
    id: str
    text: str
    metadata: dict[str, Any] = Field(default_factory=dict)
    embedding: list[float] = Field(default_factory=list)


def _compute_mock_embedding(text: str, dim: int = 16) -> list[float]:
    """Deterministic normalized pseudo-embedding vector for cosine similarity."""
    cleaned = re.sub(r"[^a-zA-Z0-9\s]", "", text.lower())
    words = cleaned.split()
    vec = [0.0] * dim
    if not words:
        return [1.0 / math.sqrt(dim)] * dim

    for i, word in enumerate(words):
        h = sum(ord(c) for c in word)
        idx = h % dim
        vec[idx] += 1.0 / (1.0 + (i * 0.1))

    # Normalize vector to unit length
    norm = math.sqrt(sum(x * x for x in vec))
    if norm > 0:
        vec = [x / norm for x in vec]
    return vec


def cosine_similarity(v1: list[float], v2: list[float]) -> float:
    if len(v1) != len(v2) or not v1:
        return 0.0
    return sum(a * b for a, b in zip(v1, v2))


class MemoryService:
    """Manages short-term working memory and long-term semantic vector storage."""

    def __init__(self) -> None:
        self._working_memory: dict[str, list[dict[str, Any]]] = {}
        self._vector_store: list[MemoryRecord] = []
        self._seed_default_memories()

    def _seed_default_memories(self) -> None:
        """Seed foundational domain guidelines and episodic lessons."""
        seeds = [
            ("mem_001", "Always verify mathematical operations using math_calculator before finalizing quarterly financial reports.", {"category": "rule"}),
            ("mem_002", "When demographic census data is requested, retrieve authoritative statistics via knowledge_search.", {"category": "rule"}),
            ("mem_003", "When code sandbox hits memory limit or timeout, degrade to analytical closed-form formula.", {"category": "lesson"}),
        ]
        for mid, text, meta in seeds:
            self.store_long_term_memory(memory_id=mid, content=text, metadata=meta)

    # Short-term scratchpad
    def append_working_memory(self, session_id: str, entry: dict[str, Any]) -> None:
        if session_id not in self._working_memory:
            self._working_memory[session_id] = []
        self._working_memory[session_id].append(entry)

    def get_working_memory(self, session_id: str) -> list[dict[str, Any]]:
        return self._working_memory.get(session_id, [])

    def clear_working_memory(self, session_id: str) -> None:
        self._working_memory.pop(session_id, None)

    # Long-term semantic store
    def store_long_term_memory(self, memory_id: str, content: str, metadata: dict[str, Any] | None = None) -> MemoryRecord:
        emb = _compute_mock_embedding(content)
        rec = MemoryRecord(id=memory_id, text=content, metadata=metadata or {}, embedding=emb)
        self._vector_store.append(rec)
        return rec

    def search_semantic_memories(self, query: str, top_k: int = 3, threshold: float = 0.2) -> list[dict[str, Any]]:
        query_emb = _compute_mock_embedding(query)
        scored: list[tuple[float, MemoryRecord]] = []
        for rec in self._vector_store:
            sim = cosine_similarity(query_emb, rec.embedding)
            if sim >= threshold:
                scored.append((sim, rec))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [
            {
                "memory_id": r.id,
                "text": r.text,
                "similarity": round(score, 3),
                "metadata": r.metadata,
            }
            for score, r in scored[:top_k]
        ]


default_memory_service = MemoryService()
