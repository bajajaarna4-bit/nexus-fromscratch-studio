import httpx

from domain.interfaces.embedding_provider import IEmbeddingProvider


class OpenAIEmbeddingProvider(IEmbeddingProvider):
    """OpenAI text-embedding-3-large / text-embedding-3-small provider."""

    def __init__(self, api_key: str, model: str = "text-embedding-3-large", dim: int = 1024) -> None:
        self.api_key = api_key
        self.model = model
        self._dim = dim

    @property
    def dimension(self) -> int:
        return self._dim

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                "https://api.openai.com/v1/embeddings",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={"input": texts, "model": self.model, "dimensions": self._dim},
            )
            resp.raise_for_status()
            data = resp.json()["data"]
            data.sort(key=lambda item: item["index"])
            return [item["embedding"] for item in data]
