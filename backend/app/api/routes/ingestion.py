from __future__ import annotations

from fastapi import APIRouter, Depends, Request, UploadFile
from sqlalchemy.orm import Session
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.auth.jwt import get_current_user
from app.auth.permissions import require_role
from app.models.user import User
from app.db.session import get_db
from app.schemas.ingestion import IngestionResult
from app.services.engine.detection_service import DetectionService
from app.services.ingestion.ingestion_service import IngestionService
from app.services.sample.sample_data_service import SampleDataService
from app.services.audit.audit_service import AuditService


router = APIRouter(prefix="/ingestion")
limiter = Limiter(key_func=get_remote_address)


@router.post("/upload")
@limiter.limit("10/minute")
async def upload_file(
    request: Request,
    file: UploadFile,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> IngestionResult:
    """Upload a file for ingestion. Rate limited to 10 requests/minute."""
    content = await file.read()
    svc = IngestionService()
    ingested = svc.ingest_file(db, filename=file.filename or "upload.bin", content_type=file.content_type, content=content)
    detection = DetectionService().run(db)
    AuditService().record_event(
        db,
        event_type="ingestion_upload",
        actor=current_user.email,
        user_id=current_user.id,
        user_email=current_user.email,
        payload={"filename": file.filename, "ingested": ingested, "detection": detection}
    )
    return IngestionResult(status="ok", ingested={**ingested, "detection": detection})


@router.post("/ingest-sample")
@require_role("admin")
def ingest_sample_pack(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    """Ingest sample data pack. Requires admin role."""
    generated = SampleDataService().ingest_sample_pack(db)
    detection = DetectionService().run(db)
    AuditService().record_event(
        db,
        event_type="ingestion_sample",
        actor=current_user.email,
        user_id=current_user.id,
        user_email=current_user.email,
        payload={"generated": generated, "detection": detection}
    )
    return {"status": "ok", "generated": generated, "detection": detection}


