
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from api.dependencies import get_current_user, verify_workspace_access
from domain.entities.user import User
from domain.entities.workspace import Workspace, WorkspaceMember
from domain.schemas.workspace_schema import (
    WorkspaceCreate,
    WorkspaceMemberAdd,
    WorkspaceResponse,
    WorkspaceUpdate,
)
from infrastructure.db.session import get_db

router = APIRouter(prefix="/workspaces", tags=["Workspaces"])


@router.get("", response_model=list[WorkspaceResponse])
async def list_user_workspaces(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[WorkspaceResponse]:
    """Retrieve all workspaces where the current user is an owner or member."""
    stmt = (
        select(Workspace)
        .join(WorkspaceMember, WorkspaceMember.workspace_id == Workspace.id)
        .where(WorkspaceMember.user_id == current_user.id)
        .order_by(Workspace.created_at.desc())
    )
    result = await db.execute(stmt)
    workspaces = result.scalars().all()
    return [WorkspaceResponse.model_validate(ws) for ws in workspaces]


@router.post("", response_model=WorkspaceResponse, status_code=status.HTTP_201_CREATED)
async def create_workspace(
    payload: WorkspaceCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> WorkspaceResponse:
    """Create a new workspace and assign owner role to the creator."""
    # Check slug collision
    existing = await db.execute(select(Workspace).where(Workspace.slug == payload.slug))
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A workspace with this slug already exists",
        )
    
    workspace = Workspace(
        name=payload.name,
        slug=payload.slug,
        description=payload.description or "",
        owner_id=current_user.id,
        confidence_threshold_high=payload.confidence_threshold_high,
        confidence_threshold_medium=payload.confidence_threshold_medium,
        enable_web_fallback=payload.enable_web_fallback,
    )
    db.add(workspace)
    await db.flush()

    # Add owner membership
    member = WorkspaceMember(
        workspace_id=workspace.id,
        user_id=current_user.id,
        role="owner",
    )
    db.add(member)
    await db.commit()
    await db.refresh(workspace)

    return WorkspaceResponse.model_validate(workspace)


@router.get("/{workspace_id}", response_model=WorkspaceResponse)
async def get_workspace_details(
    workspace: Workspace = Depends(verify_workspace_access),
) -> WorkspaceResponse:
    """Get single workspace configuration details."""
    return WorkspaceResponse.model_validate(workspace)


@router.patch("/{workspace_id}", response_model=WorkspaceResponse)
async def update_workspace(
    payload: WorkspaceUpdate,
    workspace: Workspace = Depends(verify_workspace_access),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> WorkspaceResponse:
    """Update workspace thresholds or settings."""
    if workspace.owner_id != current_user.id and not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only workspace owners can modify workspace settings",
        )
    
    if payload.name is not None:
        workspace.name = payload.name
    if payload.description is not None:
        workspace.description = payload.description
    if payload.confidence_threshold_high is not None:
        workspace.confidence_threshold_high = payload.confidence_threshold_high
    if payload.confidence_threshold_medium is not None:
        workspace.confidence_threshold_medium = payload.confidence_threshold_medium
    if payload.enable_web_fallback is not None:
        workspace.enable_web_fallback = payload.enable_web_fallback
    
    await db.commit()
    await db.refresh(workspace)
    return WorkspaceResponse.model_validate(workspace)


@router.post("/{workspace_id}/members", status_code=status.HTTP_201_CREATED)
async def add_workspace_member(
    payload: WorkspaceMemberAdd,
    workspace: Workspace = Depends(verify_workspace_access),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    """Add a new member to the workspace."""
    if workspace.owner_id != current_user.id and not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only workspace owners can add members",
        )
    
    user_res = await db.execute(select(User).where(User.email == payload.user_email))
    target_user = user_res.scalar_one_or_none()
    if not target_user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    
    # Check if already a member
    existing = await db.execute(
        select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == workspace.id,
            WorkspaceMember.user_id == target_user.id
        )
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="User is already a member of this workspace")
    
    new_member = WorkspaceMember(
        workspace_id=workspace.id,
        user_id=target_user.id,
        role=payload.role,
    )
    db.add(new_member)
    await db.commit()

    return {"message": f"Successfully added {target_user.email} as {payload.role}"}
