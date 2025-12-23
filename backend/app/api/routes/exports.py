from __future__ import annotations

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.services.exports.export_service import ExportService


router = APIRouter(prefix="/exports")


@router.post("/audit.csv")
def export_audit_csv(db: Session = Depends(get_db)):
    content, filename, key = ExportService().export_audit_csv(db)
    return StreamingResponse(
        iter([content]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=\"{filename}\"", "X-Docstore-Key": key},
    )


@router.post("/audit.pdf")
def export_audit_pdf(db: Session = Depends(get_db)):
    content, filename, key = ExportService().export_audit_pdf(db)
    return StreamingResponse(
        iter([content]),
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=\"{filename}\"", "X-Docstore-Key": key},
    )
