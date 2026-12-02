"""Route collections for the SelfLearner API."""
from app.api.routes.health import router as health_router
from app.api.routes.agent import router as agent_router
from app.api.routes.ingest import router as ingest_router
from app.api.routes.metrics import router as metrics_router
from app.api.routes.safety import router as safety_router
from app.api.routes.ws import router as ws_router

__all__ = ["health_router", "agent_router", "ingest_router", "metrics_router", "safety_router", "ws_router"]
