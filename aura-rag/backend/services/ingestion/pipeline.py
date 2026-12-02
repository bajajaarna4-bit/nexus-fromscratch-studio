import json
from collections.abc import Callable

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from domain.entities.chunk import Chunk
from domain.entities.document import Document
from domain.interfaces.embedding_provider import IEmbeddingProvider
from domain.interfaces.vector_store import IVectorStore, VectorRecord
from services.ingestion.chunker import RecursiveSemanticChunker
from services.ingestion.deduplicator import compute_sha256
from services.ingestion.parser import DocumentParser


class IngestionPipeline:
    """End-to-end async document ingestion: dedup -> parse -> chunk -> embed -> index."""

    def __init__(
        self,
        vector_store: IVectorStore,
        embedding_provider: IEmbeddingProvider,
        parser: DocumentParser | None = None,
        chunker: RecursiveSemanticChunker | None = None,
    ) -> None:
        self.vector_store = vector_store
        self.embedder = embedding_provider
        self.parser = parser or DocumentParser()
        self.chunker = chunker or RecursiveSemanticChunker()

    async def ingest_bytes(
        self,
        db: AsyncSession,
        workspace_id: str,
        filename: str,
        content: bytes,
        file_type: str | None = None,
        source_url: str = "",
        metadata: dict | None = None,
        on_progress: Callable[[str, float, str], None] | None = None,
    ) -> tuple[Document, bool]:
        """Ingest raw file bytes. Returns (Document, was_deduplicated)."""
        doc_hash = compute_sha256(content)
        existing_res = await db.execute(
            select(Document).where(
                Document.workspace_id == workspace_id,
                Document.content_hash == doc_hash,
            )
        )
        existing = existing_res.scalar_one_or_none()
        if existing:
            if on_progress:
                on_progress("completed", 1.0, "Document already indexed (deduplicated)")
            return existing, True

        ext = (file_type or filename.rsplit(".", 1)[-1]).lower().strip()
        doc = Document(
            workspace_id=workspace_id,
            title=filename,
            file_type=ext,
            source_url=source_url,
            content_hash=doc_hash,
            status="processing",
            file_size_bytes=len(content),
            metadata_json=json.dumps(metadata or {}),
        )
        db.add(doc)
        await db.flush()

        try:
            if on_progress:
                on_progress("parsing", 0.25, f"Parsing {filename}...")
            parsed = self.parser.parse_bytes(content, filename, ext)
            doc.total_pages = parsed.total_pages

            if on_progress:
                on_progress("chunking", 0.50, "Splitting into semantic chunks...")
            text_chunks = self.chunker.chunk_document(parsed)

            if not text_chunks:
                doc.status = "completed"
                doc.total_chunks = 0
                await db.commit()
                await db.refresh(doc)
                return doc, False

            if on_progress:
                on_progress("embedding", 0.75, f"Embedding {len(text_chunks)} chunks...")
            embeddings = await self.embedder.embed_texts([c.content for c in text_chunks])

            db_chunks: list[Chunk] = []
            vector_records: list[VectorRecord] = []
            for tc, emb in zip(text_chunks, embeddings, strict=False):
                chunk_entity = Chunk(
                    document_id=doc.id,
                    workspace_id=workspace_id,
                    chunk_index=tc.chunk_index,
                    content=tc.content,
                    char_start=tc.char_start,
                    char_end=tc.char_end,
                    page_number=tc.page_number,
                    section_heading=tc.section_heading,
                    content_hash=tc.content_hash,
                    embedding_json=json.dumps(emb),
                )
                db.add(chunk_entity)
                db_chunks.append(chunk_entity)

            await db.flush()

            for chunk_entity, emb in zip(db_chunks, embeddings, strict=False):
                vector_records.append(
                    VectorRecord(
                        chunk_id=chunk_entity.id,
                        workspace_id=workspace_id,
                        document_id=doc.id,
                        content=chunk_entity.content,
                        embedding=emb,
                        metadata={
                            "doc_title": doc.title,
                            "page_number": chunk_entity.page_number,
                            "section_heading": chunk_entity.section_heading,
                            "char_start": chunk_entity.char_start,
                            "char_end": chunk_entity.char_end,
                            "source_url": doc.source_url,
                            "file_type": doc.file_type,
                        },
                    )
                )

            if on_progress:
                on_progress("indexing", 0.90, "Upserting vectors into store...")
            await self.vector_store.upsert(vector_records)

            doc.total_chunks = len(db_chunks)
            doc.status = "completed"
            await db.commit()
            await db.refresh(doc)

            if on_progress:
                on_progress("completed", 1.0, f"Indexed {doc.total_chunks} chunks")
            return doc, False
        except Exception as exc:
            doc.status = "failed"
            doc.error_message = str(exc)
            await db.commit()
            raise
