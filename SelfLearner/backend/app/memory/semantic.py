import hashlib
import math
import uuid
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional
from pydantic import BaseModel, Field

from app.core.logging import get_logger
from app.safety.trust import SourceTrustPolicy

logger = get_logger("selflearner.memory.semantic")

DEFAULT_VECTOR_DIM = 128


def generate_deterministic_embedding(text: str, dim: int = DEFAULT_VECTOR_DIM) -> List[float]:
    """Generate a normalized semantic embedding vector from text using words and character n-grams.
    
    Produces consistent dense vectors where similar textual contents yield higher cosine similarity.
    """
    clean = text.lower().strip()
    if not clean:
        return [0.0] * dim

    words = clean.split()
    tokens = list(words)
    for word in words:
        if len(word) >= 3:
            for i in range(len(word) - 2):
                tokens.append(word[i:i+3])

    vec = [0.0] * dim
    for token in tokens:
        idx1 = int(hashlib.md5(token.encode("utf-8")).hexdigest(), 16) % dim
        idx2 = int(hashlib.sha256(token.encode("utf-8")).hexdigest()[:16], 16) % dim
        vec[idx1] += 1.0
        vec[idx2] += 0.5

    # L2 normalize
    norm = math.sqrt(sum(x * x for x in vec))
    if norm > 0:
        vec = [x / norm for x in vec]
    return vec


def cosine_similarity(v1: List[float], v2: List[float]) -> float:
    """Compute cosine similarity between two normalized vectors."""
    if not v1 or not v2 or len(v1) != len(v2):
        return 0.0
    dot = sum(a * b for a, b in zip(v1, v2))
    norm1 = math.sqrt(sum(a * a for a in v1))
    norm2 = math.sqrt(sum(b * b for b in v2))
    if norm1 == 0 or norm2 == 0:
        return 0.0
    return max(-1.0, min(1.0, dot / (norm1 * norm2)))


class SemanticRecord(BaseModel):
    """A semantic memory record stored with vector embedding and rich metadata."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    content: str
    embedding: List[float] = Field(default_factory=list)
    source: str = "agent"  # e.g. "user", "task_execution", "documentation", "reflection"
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    confidence_score: float = Field(default=1.0, ge=0.0, le=1.0)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class SearchResult(BaseModel):
    """Result of a semantic vector similarity search."""
    record: SemanticRecord
    score: float = Field(ge=-1.0, le=1.0)


class SemanticMemory:
    """Long-term semantic vector memory with Qdrant integration and embedded vector fallback."""

    def __init__(
        self,
        qdrant_url: Optional[str] = "http://localhost:6333",
        collection_name: str = "selflearner_memory",
        vector_dim: int = DEFAULT_VECTOR_DIM,
        embedder: Optional[Callable[[str], List[float]]] = None,
        trust_policy: Optional[SourceTrustPolicy] = None,
    ) -> None:
        if qdrant_url:
            self.qdrant_url = qdrant_url.rstrip("/")
            self._qdrant_available: Optional[bool] = None
        else:
            self.qdrant_url = None
            self._qdrant_available = False

        self.collection_name = collection_name
        self.vector_dim = vector_dim
        self.embedder = embedder or (lambda text: generate_deterministic_embedding(text, dim=vector_dim))
        self.trust_policy = trust_policy or SourceTrustPolicy()

        # In-memory / fallback store for instant local queries and resilient offline operation
        self._local_records: Dict[str, SemanticRecord] = {}

    async def _check_qdrant_available(self) -> bool:
        """Check if external Qdrant container is reachable."""
        if self._qdrant_available is not None:
            return self._qdrant_available
        if not self.qdrant_url:
            self._qdrant_available = False
            return False
        try:
            import httpx
            async with httpx.AsyncClient(timeout=0.5) as client:
                res = await client.get(f"{self.qdrant_url}/collections")
                self._qdrant_available = (res.status_code == 200)
        except Exception:
            self._qdrant_available = False
        return self._qdrant_available

    async def _ensure_qdrant_collection(self) -> None:
        """Ensure collection exists in Qdrant with proper vector size."""
        if not await self._check_qdrant_available() or not self.qdrant_url:
            return
        try:
            import httpx
            async with httpx.AsyncClient(timeout=1.0) as client:
                res = await client.get(f"{self.qdrant_url}/collections/{self.collection_name}")
                if res.status_code == 404:
                    payload = {
                        "vectors": {
                            "size": self.vector_dim,
                            "distance": "Cosine",
                        }
                    }
                    await client.put(f"{self.qdrant_url}/collections/{self.collection_name}", json=payload)
        except Exception as exc:
            logger.warning(f"Could not initialize Qdrant collection: {exc}")

    async def add(
        self,
        content: str,
        source: str = "agent",
        confidence_score: float = 1.0,
        metadata: Optional[Dict[str, Any]] = None,
        record_id: Optional[str] = None,
        embedding: Optional[List[float]] = None,
    ) -> SemanticRecord:
        """Embed, store, and index a semantic memory record."""
        rec_id = record_id or str(uuid.uuid4())
        meta = dict(metadata or {})
        incoming_trust = self.trust_policy.score_source(source, explicit_score=meta.get("trust_score"))
        meta.setdefault("trust_score", incoming_trust)

        # Guard against low-trust sources overwriting existing high-trust memories
        if rec_id in self._local_records:
            existing = self._local_records[rec_id]
            trust_eval = self.trust_policy.can_overwrite(
                existing_source=existing.source,
                existing_confidence=existing.confidence_score,
                new_source=source,
                new_confidence=confidence_score,
                existing_trust_score=existing.metadata.get("trust_score"),
                new_trust_score=incoming_trust,
                record_id=rec_id,
            )
            if not trust_eval.allowed_to_overwrite:
                return existing

        vec = embedding if embedding is not None else self.embedder(content)

        record = SemanticRecord(
            id=rec_id,
            content=content,
            embedding=vec,
            source=source,
            timestamp=datetime.now(timezone.utc),
            confidence_score=max(0.0, min(1.0, confidence_score)),
            metadata=meta,
        )

        self._local_records[rec_id] = record

        if await self._check_qdrant_available() and self.qdrant_url:
            try:
                await self._ensure_qdrant_collection()
                import httpx
                point_id = str(uuid.UUID(rec_id)) if self._is_valid_uuid(rec_id) else str(uuid.uuid5(uuid.NAMESPACE_DNS, rec_id))
                point_payload = {
                    "points": [
                        {
                            "id": point_id,
                            "vector": vec,
                            "payload": {
                                "original_id": rec_id,
                                "content": content,
                                "source": source,
                                "timestamp": record.timestamp.isoformat(),
                                "confidence_score": record.confidence_score,
                                "metadata": record.metadata,
                            },
                        }
                    ]
                }
                async with httpx.AsyncClient(timeout=1.0) as client:
                    await client.put(
                        f"{self.qdrant_url}/collections/{self.collection_name}/points",
                        json=point_payload,
                    )
            except Exception as exc:
                logger.warning(f"Failed to sync point to Qdrant: {exc}")

        return record

    def _is_valid_uuid(self, val: str) -> bool:
        try:
            uuid.UUID(str(val))
            return True
        except ValueError:
            return False

    async def search(
        self,
        query: str,
        limit: int = 5,
        min_confidence: float = 0.0,
        score_threshold: float = 0.0,
    ) -> List[SearchResult]:
        """Search semantic memories by query text via vector cosine similarity."""
        query_vec = self.embedder(query)

        if await self._check_qdrant_available() and self.qdrant_url:
            try:
                import httpx
                payload = {
                    "vector": query_vec,
                    "limit": limit,
                    "with_payload": True,
                    "with_vector": True,
                }
                async with httpx.AsyncClient(timeout=1.0) as client:
                    res = await client.post(
                        f"{self.qdrant_url}/collections/{self.collection_name}/points/search",
                        json=payload,
                    )
                    if res.status_code == 200:
                        data = res.json().get("result", [])
                        results = []
                        for item in data:
                            score = float(item.get("score", 0.0))
                            p = item.get("payload", {})
                            conf = float(p.get("confidence_score", 1.0))
                            if conf >= min_confidence and score >= score_threshold:
                                rec = SemanticRecord(
                                    id=p.get("original_id", str(item.get("id"))),
                                    content=p.get("content", ""),
                                    embedding=item.get("vector") or [],
                                    source=p.get("source", "agent"),
                                    timestamp=datetime.fromisoformat(p.get("timestamp", datetime.now(timezone.utc).isoformat())),
                                    confidence_score=conf,
                                    metadata=p.get("metadata", {}),
                                )
                                results.append(SearchResult(record=rec, score=score))
                        if results:
                            return results
            except Exception as exc:
                logger.warning(f"Qdrant search fallback to local: {exc}")

        # Local vector cosine similarity search
        scored: List[SearchResult] = []
        for rec in self._local_records.values():
            if rec.confidence_score < min_confidence:
                continue
            sim = cosine_similarity(query_vec, rec.embedding)
            if sim >= score_threshold:
                scored.append(SearchResult(record=rec, score=round(sim, 4)))

        scored.sort(key=lambda x: x.score, reverse=True)
        return scored[:limit]

    async def get(self, record_id: str) -> Optional[SemanticRecord]:
        """Fetch a specific record by ID."""
        return self._local_records.get(record_id)

    async def delete(self, record_id: str) -> bool:
        """Remove a record by ID from memory and Qdrant."""
        deleted = False
        if record_id in self._local_records:
            del self._local_records[record_id]
            deleted = True

        if await self._check_qdrant_available() and self.qdrant_url:
            try:
                import httpx
                point_id = str(uuid.UUID(record_id)) if self._is_valid_uuid(record_id) else str(uuid.uuid5(uuid.NAMESPACE_DNS, record_id))
                payload = {"points": [point_id]}
                async with httpx.AsyncClient(timeout=1.0) as client:
                    await client.post(
                        f"{self.qdrant_url}/collections/{self.collection_name}/points/delete",
                        json=payload,
                    )
            except Exception as exc:
                logger.warning(f"Failed to delete point in Qdrant: {exc}")

        return deleted

    async def list_all(self) -> List[SemanticRecord]:
        """List all stored semantic records."""
        return list(self._local_records.values())

    async def count(self) -> int:
        """Return total count of semantic records."""
        return len(self._local_records)

    async def clear(self) -> None:
        """Clear all semantic records."""
        self._local_records.clear()
