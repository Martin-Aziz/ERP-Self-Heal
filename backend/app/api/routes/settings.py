from __future__ import annotations

from fastapi import APIRouter

from app.core.config import settings


router = APIRouter(prefix="/settings")


@router.get("")
def get_settings() -> dict:
    return {
        "confidenceThreshold": settings.confidence_threshold,
        "llmProvider": settings.llm_provider,
        "readOnlyToErp": True,
    }
