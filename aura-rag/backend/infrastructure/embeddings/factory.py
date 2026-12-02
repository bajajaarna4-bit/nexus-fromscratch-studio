from core.config import settings
from domain.interfaces.embedding_provider import IEmbeddingProvider
from infrastructure.embeddings.mock_provider import MockEmbeddingProvider
from infrastructure.embeddings.openai_provider import OpenAIEmbeddingProvider


def get_embedding_provider() -> IEmbeddingProvider:
    """Factory returning configured embedding provider."""
    provider = settings.EMBEDDING_PROVIDER.lower()
    if provider == "openai" and settings.OPENAI_API_KEY:
        return OpenAIEmbeddingProvider(
            api_key=settings.OPENAI_API_KEY,
            model=settings.EMBEDDING_MODEL_NAME or "text-embedding-3-large",
            dim=settings.VECTOR_DIMENSION,
        )
    return MockEmbeddingProvider(dim=256)
