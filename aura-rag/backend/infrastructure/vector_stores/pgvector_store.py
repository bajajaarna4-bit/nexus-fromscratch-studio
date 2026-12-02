import json
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from domain.interfaces.vector_store import IVectorStore, VectorRecord, VectorSearchResult


class PgVectorStore(IVectorStore):
    """PostgreSQL + pgvector HNSW vector store adapter."""

    def __init__(self, session_factory: async_sessionmaker[AsyncSession], table_name: str = "aura_rag_vectors") -> None:
        self.session_factory = session_factory
        self.table_name = table_name

    async def upsert(self, records: list[VectorRecord]) -> int:
        if not records:
            return 0
        async with self.session_factory() as session:
            for rec in records:
                vec_str = "[" + ",".join(f"{x:.6f}" for x in rec.embedding) + "]"
                await session.execute(
                    text(
                        f"""
                        INSERT INTO {self.table_name} (chunk_id, workspace_id, document_id, content, embedding, metadata)
                        VALUES (:chunk_id, :workspace_id, :document_id, :content, :embedding::vector, :metadata::jsonb)
                        ON CONFLICT (chunk_id) DO UPDATE SET
                            content = EXCLUDED.content,
                            embedding = EXCLUDED.embedding,
                            metadata = EXCLUDED.metadata
                        """
                    ),
                    {
                        "chunk_id": rec.chunk_id,
                        "workspace_id": rec.workspace_id,
                        "document_id": rec.document_id,
                        "content": rec.content,
                        "embedding": vec_str,
                        "metadata": json.dumps(rec.metadata),
                    },
                )
            await session.commit()
        return len(records)

    async def search(
        self,
        workspace_id: str,
        query_embedding: list[float],
        top_k: int = 10,
        filters: dict[str, Any] | None = None,
    ) -> list[VectorSearchResult]:
        vec_str = "[" + ",".join(f"{x:.6f}" for x in query_embedding) + "]"
        async with self.session_factory() as session:
            result = await session.execute(
                text(
                    f"""
                    SELECT chunk_id, document_id, workspace_id, content, metadata,
                           1 - (embedding <=> :query_vec::vector) AS score
                    FROM {self.table_name}
                    WHERE workspace_id = :workspace_id
                    ORDER BY embedding <=> :query_vec::vector
                    LIMIT :top_k
                    """
                ),
                {"workspace_id": workspace_id, "query_vec": vec_str, "top_k": top_k},
            )
            rows = result.fetchall()
            return [
                VectorSearchResult(
                    chunk_id=row[0],
                    document_id=row[1],
                    workspace_id=row[2],
                    content=row[3],
                    metadata=row[4] if isinstance(row[4], dict) else json.loads(row[4] or "{}"),
                    score=float(row[5]),
                )
                for row in rows
            ]

    async def delete_by_document(self, workspace_id: str, document_id: str) -> int:
        async with self.session_factory() as session:
            res = await session.execute(
                text(f"DELETE FROM {self.table_name} WHERE workspace_id = :ws AND document_id = :doc"),
                {"ws": workspace_id, "doc": document_id},
            )
            await session.commit()
            return int(getattr(res, "rowcount", 0) or 0)

    async def delete_by_workspace(self, workspace_id: str) -> int:
        async with self.session_factory() as session:
            res = await session.execute(
                text(f"DELETE FROM {self.table_name} WHERE workspace_id = :ws"),
                {"ws": workspace_id},
            )
            await session.commit()
            return int(getattr(res, "rowcount", 0) or 0)
