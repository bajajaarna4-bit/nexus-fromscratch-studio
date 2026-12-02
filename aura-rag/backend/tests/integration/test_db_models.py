import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from domain.entities.chunk import Chunk
from domain.entities.document import Document
from domain.entities.user import User
from domain.entities.workspace import Workspace, WorkspaceMember


@pytest.mark.asyncio
async def test_database_model_creation_and_relations(test_db_session: AsyncSession):
    # Create user
    user = User(
        email="astral@aurarag.io",
        hashed_password="hashed_pass_placeholder",
        full_name="Astral Traveler",
        role="admin",
    )
    test_db_session.add(user)
    await test_db_session.flush()
    assert user.id is not None

    # Create workspace
    workspace = Workspace(
        name="Astral Research Lab",
        slug="astral-lab",
        owner_id=user.id,
        confidence_threshold_high=0.80,
    )
    test_db_session.add(workspace)
    await test_db_session.flush()
    assert workspace.id is not None

    # Link member
    member = WorkspaceMember(
        workspace_id=workspace.id,
        user_id=user.id,
        role="owner",
    )
    test_db_session.add(member)

    # Create document
    doc = Document(
        workspace_id=workspace.id,
        title="Cosmic Navigation Protocols",
        file_type="pdf",
        content_hash="abc123sha256hash",
        status="completed",
        total_pages=5,
        total_chunks=2,
    )
    test_db_session.add(doc)
    await test_db_session.flush()

    # Create chunks
    chunk1 = Chunk(
        document_id=doc.id,
        workspace_id=workspace.id,
        chunk_index=0,
        content="Section 1: Quantum wormhole alignment.",
        content_hash="chunkhash1",
        page_number=1,
    )
    chunk2 = Chunk(
        document_id=doc.id,
        workspace_id=workspace.id,
        chunk_index=1,
        content="Section 2: Gravitational lens calibration.",
        content_hash="chunkhash2",
        page_number=2,
    )
    test_db_session.add_all([chunk1, chunk2])
    await test_db_session.commit()

    # Verify query and cascading relationships
    result = await test_db_session.execute(select(Document).where(Document.id == doc.id))
    fetched_doc = result.scalar_one()
    assert fetched_doc.title == "Cosmic Navigation Protocols"
    
    chunks_res = await test_db_session.execute(select(Chunk).where(Chunk.document_id == doc.id))
    chunks = chunks_res.scalars().all()
    assert len(chunks) == 2
