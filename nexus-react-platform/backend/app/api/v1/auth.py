"""Authentication, JWT token lifecycle, and user profile management."""

from __future__ import annotations
from typing import Annotated, Any
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr
from backend.app.api.deps import CurrentUser, get_current_user
from backend.app.core.security import (
    UserRole,
    create_access_token,
    create_refresh_token,
    decode_jwt_token,
    hash_password,
    verify_password,
)

router = APIRouter(prefix="/auth", tags=["Authentication & RBAC"])


class LoginRequest(BaseModel):
    email: str
    password: str


class RegisterRequest(BaseModel):
    email: str
    password: str
    role: UserRole = UserRole.DEVELOPER


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: dict[str, Any]


class RefreshRequest(BaseModel):
    refresh_token: str


# In-memory user database for demo and standalone operation
USER_DB: dict[str, dict[str, Any]] = {
    "admin@nexus-react.io": {
        "id": "usr_admin_001",
        "email": "admin@nexus-react.io",
        "password_hash": hash_password("admin1234"),
        "role": UserRole.ADMIN,
    },
    "dev@nexus-react.io": {
        "id": "usr_dev_002",
        "email": "dev@nexus-react.io",
        "password_hash": hash_password("developer1234"),
        "role": UserRole.DEVELOPER,
    },
    "viewer@nexus-react.io": {
        "id": "usr_viewer_003",
        "email": "viewer@nexus-react.io",
        "password_hash": hash_password("viewer1234"),
        "role": UserRole.VIEWER,
    },
}


@router.post("/login", response_model=TokenResponse)
async def login(payload: LoginRequest) -> TokenResponse:
    """Authenticate with email and password to receive JWT tokens."""
    user = USER_DB.get(payload.email)
    if not user or not verify_password(payload.password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password credentials.",
        )

    access_token = create_access_token(user["id"], user["email"], user["role"])
    refresh_token = create_refresh_token(user["id"])

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        user={"id": user["id"], "email": user["email"], "role": user["role"].value},
    )


@router.post("/register", response_model=TokenResponse)
async def register(payload: RegisterRequest) -> TokenResponse:
    """Register a new user account."""
    if payload.email in USER_DB:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Account with this email already exists.",
        )

    user_id = f"usr_{len(USER_DB) + 1:03d}"
    USER_DB[payload.email] = {
        "id": user_id,
        "email": payload.email,
        "password_hash": hash_password(payload.password),
        "role": payload.role,
    }

    access_token = create_access_token(user_id, payload.email, payload.role)
    refresh_token = create_refresh_token(user_id)

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        user={"id": user_id, "email": payload.email, "role": payload.role.value},
    )


@router.post("/refresh", response_model=dict[str, str])
async def refresh_token(payload: RefreshRequest) -> dict[str, str]:
    """Rotate and refresh access token."""
    decoded = decode_jwt_token(payload.refresh_token)
    if not decoded or decoded.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token.",
        )

    user_id = decoded["sub"]
    # Find user
    user = next((u for u in USER_DB.values() if u["id"] == user_id), None)
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    new_access = create_access_token(user["id"], user["email"], user["role"])
    return {"access_token": new_access, "token_type": "bearer"}


@router.get("/me")
async def get_current_user_profile(
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
) -> dict[str, Any]:
    """Get the current authenticated user's clearance and profile."""
    return {
        "user_id": current_user.user_id,
        "email": current_user.email,
        "role": current_user.role.value,
        "clearance_level": 3 if current_user.role == UserRole.ADMIN else 2 if current_user.role == UserRole.DEVELOPER else 1,
    }
