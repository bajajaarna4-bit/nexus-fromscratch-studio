from core.config import settings
from domain.interfaces.vector_store import IVectorStore
from infrastructure.db.session import async_session_factory
from infrastructure.vector_stores.in_memory_store import InMemoryVectorStore
from infrastructure.vector_stores.pgvector_store import PgVectorStore

_SINGLETON_MEMORY_STORE = InMemoryVectorStore()


def get_vector_store() -> IVectorStore:
    """Return configured IVectorStore implementation."""
    backend = settings.VECTOR_STORE_BACKEND.lower()
    if backend == "pgvector" and not settings.USE_SQLITE_FALLBACK:
        return PgVectorStore(async_session_factory, settings.PGVECTOR_COLLECTION_NAME)
    return _SINGLETON_MEMORY_STORE
