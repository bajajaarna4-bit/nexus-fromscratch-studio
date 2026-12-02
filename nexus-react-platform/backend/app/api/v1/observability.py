"""Observability, Prometheus metrics, and system diagnostics endpoints."""

from __future__ import annotations
from typing import Any
from fastapi import APIRouter
from fastapi.responses import PlainTextResponse
from backend.app.services.observability import default_observability_service

router = APIRouter(prefix="/observability", tags=["Observability & Metrics"])


@router.get("/metrics", response_class=PlainTextResponse)
async def get_prometheus_metrics() -> str:
    """Expose system metrics in standard Prometheus text format."""
    return default_observability_service.generate_prometheus_metrics()


@router.get("/health")
async def get_system_health() -> dict[str, Any]:
    """Health check endpoint for Kubernetes / Docker Compose probes."""
    return default_observability_service.get_system_health()
