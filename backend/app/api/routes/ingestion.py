from __future__ import annotations

from fastapi import APIRouter, Depends, UploadFile
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.ingestion import IngestionResult
from app.services.engine.detection_service import DetectionService
from app.services.ingestion.ingestion_service import IngestionService
from app.services.sample.sample_data_service import SampleDataService
from app.services.audit.audit_service import AuditService


router = APIRouter(prefix="/ingestion")


@router.post("/upload")
async def upload_file(file: UploadFile, db: Session = Depends(get_db)) -> IngestionResult:
    content = await file.read()
    svc = IngestionService()
    ingested = svc.ingest_file(db, filename=file.filename or "upload.bin", content_type=file.content_type, content=content)
    detection = DetectionService().run(db)
    AuditService().record_event(db, event_type="ingestion_upload", actor="local-user", payload={"filename": file.filename, "ingested": ingested, "detection": detection})
    return IngestionResult(status="ok", ingested={**ingested, "detection": detection})


@router.post("/ingest-sample")
def ingest_sample_pack(db: Session = Depends(get_db)) -> dict:
    generated = SampleDataService().ingest_sample_pack(db)
    detection = DetectionService().run(db)
    AuditService().record_event(db, event_type="ingestion_sample", actor="local-user", payload={"generated": generated, "detection": detection})
    return {"status": "ok", "generated": generated, "detection": detection}


