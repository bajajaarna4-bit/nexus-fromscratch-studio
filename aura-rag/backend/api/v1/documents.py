from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from api.dependencies import verify_workspace_access
from domain.entities.chunk import Chunk
from domain.entities.document import Document
from domain.entities.workspace import Workspace
from domain.schemas.document_schema import (
    ChunkResponse,
    DocumentResponse,
    DocumentTextIngestRequest,
)
from infrastructure.db.session import get_db
from infrastructure.embeddings.factory import get_embedding_provider
from infrastructure.vector_stores.factory import get_vector_store
from services.ingestion.pipeline import IngestionPipeline

router = APIRouter(prefix="/workspaces/{workspace_id}/documents", tags=["Documents & Ingestion"])


def _get_pipeline() -> IngestionPipeline:
    return IngestionPipeline(
        vector_store=get_vector_store(),
        embedding_provider=get_embedding_provider(),
    )


@router.get("", response_model=list[DocumentResponse])
async def list_documents(
    workspace: Workspace = Depends(verify_workspace_access),
    db: AsyncSession = Depends(get_db),
) -> list[DocumentResponse]:
    res = await db.execute(
        select(Document).where(Document.workspace_id == workspace.id).order_by(Document.created_at.desc())
    )
    docs = res.scalars().all()
    return [DocumentResponse.model_validate(d) for d in docs]


@router.post("/upload", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    workspace: Workspace = Depends(verify_workspace_access),
    db: AsyncSession = Depends(get_db),
) -> DocumentResponse:
    content = await file.read()
    if not content:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is empty")
    pipeline = _get_pipeline()
    doc, _ = await pipeline.ingest_bytes(
        db=db,
        workspace_id=workspace.id,
        filename=file.filename or "untitled.txt",
        content=content,
    )
    return DocumentResponse.model_validate(doc)


@router.post("/text", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def ingest_text_document(
    payload: DocumentTextIngestRequest,
    workspace: Workspace = Depends(verify_workspace_access),
    db: AsyncSession = Depends(get_db),
) -> DocumentResponse:
    pipeline = _get_pipeline()
    doc, _ = await pipeline.ingest_bytes(
        db=db,
        workspace_id=workspace.id,
        filename=payload.title,
        content=payload.content.encode("utf-8"),
        file_type=payload.file_type,
        source_url=payload.source_url,
        metadata=payload.metadata,
    )
    return DocumentResponse.model_validate(doc)


@router.get("/{document_id}/chunks", response_model=list[ChunkResponse])
async def list_document_chunks(
    document_id: str,
    workspace: Workspace = Depends(verify_workspace_access),
    db: AsyncSession = Depends(get_db),
) -> list[ChunkResponse]:
    res = await db.execute(
        select(Chunk)
        .where(Chunk.document_id == document_id, Chunk.workspace_id == workspace.id)
        .order_by(Chunk.chunk_index.asc())
    )
    chunks = res.scalars().all()
    return [ChunkResponse.model_validate(c) for c in chunks]


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(
    document_id: str,
    workspace: Workspace = Depends(verify_workspace_access),
    db: AsyncSession = Depends(get_db),
) -> None:
    res = await db.execute(
        select(Document).where(Document.id == document_id, Document.workspace_id == workspace.id)
    )
    doc = res.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

    await get_vector_store().delete_by_document(workspace.id, doc.id)
    await db.delete(doc)
    await db.commit()
