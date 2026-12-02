"""FastAPI dependency injection utilities."""

from __future__ import annotations
from typing import Annotated, Callable
from fastapi import Depends, HTTPException, Security, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from backend.app.core.security import UserRole, decode_jwt_token
from backend.app.schemas.agent_state import StrictBaseModel

security_scheme = HTTPBearer(auto_error=False)


class CurrentUser(StrictBaseModel):
    user_id: str
    email: str
    role: UserRole


# Default mock user for zero-barrier local dev & demo
DEV_ADMIN_USER = CurrentUser(
    user_id="usr_admin_001",
    email="admin@nexus-react.io",
    role=UserRole.ADMIN,
)


async def get_current_user(
    cred: Annotated[HTTPAuthorizationCredentials | None, Security(security_scheme)],
) -> CurrentUser:
    """Extract authenticated user from JWT token, with automatic fallback for local demo mode."""
    if not cred or not cred.credentials:
        # Default to authenticated developer/admin in local development
        return DEV_ADMIN_USER

    token = cred.credentials
    payload = decode_jwt_token(token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token.",
        )

    return CurrentUser(
        user_id=payload.get("sub", "anon"),
        email=payload.get("email", "anon@nexus.io"),
        role=UserRole(payload.get("role", "developer")),
    )


def require_role(required_role: UserRole) -> Callable[[CurrentUser], CurrentUser]:
    """RBAC gatekeeper verifying minimum role clearance."""
    def _role_checker(user: Annotated[CurrentUser, Depends(get_current_user)]) -> CurrentUser:
        role_hierarchy = {
            UserRole.ADMIN: 3,
            UserRole.DEVELOPER: 2,
            UserRole.VIEWER: 1,
        }
        if role_hierarchy.get(user.role, 0) < role_hierarchy.get(required_role, 0):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied: Required minimum clearance '{required_role.value}'. You have '{user.role.value}'.",
            )
        return user

    return _role_checker
