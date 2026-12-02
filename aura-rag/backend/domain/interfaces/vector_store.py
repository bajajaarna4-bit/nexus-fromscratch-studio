from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class VectorRecord:
    """Single chunk vector record stored in a vector store."""

    chunk_id: str
    workspace_id: str
    document_id: str
    content: str
    embedding: list[float]
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class VectorSearchResult:
    """Ranked vector search hit."""

    chunk_id: str
    document_id: str
    workspace_id: str
    content: str
    score: float
    metadata: dict[str, Any] = field(default_factory=dict)


class IVectorStore(ABC):
    """Provider-agnostic vector store interface (pgvector, Qdrant, Chroma, InMemory)."""

    @abstractmethod
    async def upsert(self, records: list[VectorRecord]) -> int:
        """Insert or update vector records. Returns count upserted."""
        ...

    @abstractmethod
    async def search(
        self,
        workspace_id: str,
        query_embedding: list[float],
        top_k: int = 10,
        filters: dict[str, Any] | None = None,
    ) -> list[VectorSearchResult]:
        """Semantic similarity search isolated by workspace_id."""
        ...

    @abstractmethod
    async def delete_by_document(self, workspace_id: str, document_id: str) -> int:
        """Delete all vectors belonging to a document. Returns count deleted."""
        ...

    @abstractmethod
    async def delete_by_workspace(self, workspace_id: str) -> int:
        """Delete all vectors in a workspace."""
        ...
