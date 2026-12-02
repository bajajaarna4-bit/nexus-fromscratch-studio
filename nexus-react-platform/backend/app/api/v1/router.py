"""Aggregated API v1 Router."""

from __future__ import annotations
from fastapi import APIRouter
from backend.app.api.v1.agent import router as agent_router
from backend.app.api.v1.auth import router as auth_router
from backend.app.api.v1.datasets import router as datasets_router
from backend.app.api.v1.evaluation import router as eval_router
from backend.app.api.v1.observability import router as obs_router
from backend.app.api.v1.tools import router as tools_router

api_v1_router = APIRouter()

api_v1_router.include_router(agent_router)
api_v1_router.include_router(auth_router)
api_v1_router.include_router(tools_router)
api_v1_router.include_router(datasets_router)
api_v1_router.include_router(eval_router)
api_v1_router.include_router(obs_router)
