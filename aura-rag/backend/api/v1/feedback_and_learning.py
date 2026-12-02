from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from api.dependencies import get_current_user, verify_workspace_access
from domain.entities.feedback import Feedback
from domain.entities.knowledge_gap import KnowledgeGap
from domain.entities.user import User
from domain.entities.workspace import Workspace
from infrastructure.db.session import get_db

router = APIRouter(prefix="/workspaces/{workspace_id}/learning", tags=["Learning & Feedback"])


class FeedbackCreate(BaseModel):
    message_id: str
    rating: int = Field(ge=-1, le=1)
    correction_text: str = ""
    is_citation_disputed: bool = False
    is_missing_source: bool = False


@router.post("/feedback", status_code=status.HTTP_201_CREATED)
async def submit_feedback(
    payload: FeedbackCreate,
    workspace: Workspace = Depends(verify_workspace_access),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    existing = await db.execute(select(Feedback).where(Feedback.message_id == payload.message_id))
    fb = existing.scalar_one_or_none()
    if fb:
        fb.rating = payload.rating
        fb.correction_text = payload.correction_text
        fb.is_citation_disputed = payload.is_citation_disputed
        fb.is_missing_source = payload.is_missing_source
    else:
        fb = Feedback(
            message_id=payload.message_id,
            user_id=current_user.id,
            rating=payload.rating,
            correction_text=payload.correction_text,
            is_citation_disputed=payload.is_citation_disputed,
            is_missing_source=payload.is_missing_source,
        )
        db.add(fb)
    await db.commit()
    return {"status": "recorded", "message_id": payload.message_id}


@router.get("/gaps")
async def list_knowledge_gaps(
    workspace: Workspace = Depends(verify_workspace_access),
    db: AsyncSession = Depends(get_db),
) -> list[dict]:
    res = await db.execute(
        select(KnowledgeGap)
        .where(KnowledgeGap.workspace_id == workspace.id)
        .order_by(KnowledgeGap.created_at.desc())
    )
    gaps = res.scalars().all()
    return [
        {
            "id": g.id,
            "query": g.query,
            "reason": g.reason,
            "frequency": g.frequency,
            "status": g.status,
            "created_at": g.created_at.isoformat(),
        }
        for g in gaps
    ]


@router.post("/gaps/{gap_id}/resolve")
async def resolve_knowledge_gap(
    gap_id: str,
    workspace: Workspace = Depends(verify_workspace_access),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    res = await db.execute(
        select(KnowledgeGap).where(KnowledgeGap.id == gap_id, KnowledgeGap.workspace_id == workspace.id)
    )
    gap = res.scalar_one_or_none()
    if not gap:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Knowledge gap not found")
    gap.status = "resolved"
    await db.commit()
    return {"status": "resolved", "gap_id": gap.id}
