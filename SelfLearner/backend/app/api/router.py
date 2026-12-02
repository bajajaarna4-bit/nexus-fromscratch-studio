from fastapi import APIRouter
from app.api.routes.health import router as health_router
from app.api.routes.agent import router as agent_router
from app.api.routes.ingest import router as ingest_router
from app.api.routes.metrics import router as metrics_router
from app.api.routes.safety import router as safety_router
from app.api.routes.ws import router as ws_router

api_router = APIRouter()

# Mount routes under /api/v1
api_router.include_router(health_router, prefix="/api/v1")
api_router.include_router(agent_router, prefix="/api/v1")
api_router.include_router(ingest_router, prefix="/api/v1")
api_router.include_router(metrics_router, prefix="/api/v1")
api_router.include_router(safety_router, prefix="/api/v1")
api_router.include_router(ws_router, prefix="/api/v1")
