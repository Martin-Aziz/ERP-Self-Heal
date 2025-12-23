from __future__ import annotations

from fastapi import APIRouter

from app.api.routes.dashboard import router as dashboard_router
from app.api.routes.health import router as health_router
from app.api.routes.ingestion import router as ingestion_router
from app.api.routes.issues import router as issues_router
from app.api.routes.exports import router as exports_router
from app.api.routes.settings import router as settings_router


api_router = APIRouter(prefix="/api")
api_router.include_router(health_router, tags=["health"])
api_router.include_router(ingestion_router, tags=["ingestion"])
api_router.include_router(issues_router, tags=["issues"])
api_router.include_router(dashboard_router, tags=["dashboard"])
api_router.include_router(exports_router, tags=["exports"])
api_router.include_router(settings_router, tags=["settings"])
