from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class RerankCandidate:
    chunk_id: str
    content: str
    base_score: float
    metadata: dict


@dataclass
class RerankedItem:
    chunk_id: str
    content: str
    rerank_score: float
    base_score: float
    metadata: dict


class IRerankerProvider(ABC):
    """Cross-encoder reranker interface (bge-reranker, FlashRank, LexicalMock)."""

    @abstractmethod
    async def rerank(
        self,
        query: str,
        candidates: list[RerankCandidate],
        top_k: int = 8,
    ) -> list[RerankedItem]:
        ...
