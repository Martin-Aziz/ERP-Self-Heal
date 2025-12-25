from __future__ import annotations

from fastapi import APIRouter, Depends

from app.auth.jwt import get_current_user
from app.models.user import User
from app.core.config import settings


router = APIRouter(prefix="/settings")


@router.get("")
def get_settings(current_user: User = Depends(get_current_user)) -> dict:
    return {
        "confidenceThreshold": settings.confidence_threshold,
        "llmProvider": settings.llm_provider,
        "readOnlyToErp": True,
    }
