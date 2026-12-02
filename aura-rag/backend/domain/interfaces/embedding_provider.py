from abc import ABC, abstractmethod


class IEmbeddingProvider(ABC):
    """Provider-agnostic text embedding interface."""

    @property
    @abstractmethod
    def dimension(self) -> int:
        """Dimensionality of output embedding vectors."""
        ...

    @abstractmethod
    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Generate L2-normalized embeddings for a batch of texts."""
        ...

    async def embed_query(self, query: str) -> list[float]:
        """Generate embedding for a single query string."""
        results = await self.embed_texts([query])
        return results[0]
