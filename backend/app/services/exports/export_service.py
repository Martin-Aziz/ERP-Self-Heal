from __future__ import annotations

import csv
import io
from datetime import datetime

from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.audit import AuditEvent
from app.models.document import Document
from app.models.issue import Issue
from app.models.review import ReviewDecision
from app.models.suggestion import Suggestion
from app.services.audit.audit_service import AuditService
from app.services.docstore.s3_docstore import S3DocStore
from app.utils.json_utils import loads_json


class ExportService:
    def __init__(self) -> None:
        self._docstore = S3DocStore()
        self._audit = AuditService()

    def export_audit_csv(self, db: Session, *, actor: str = "local-user") -> tuple[bytes, str, str]:
        issues = db.scalars(select(Issue).order_by(Issue.created_at.desc())).all()
        reviews = db.scalars(select(ReviewDecision)).all()
        reviews_by_issue: dict[int, list[ReviewDecision]] = {}
        for r in reviews:
            reviews_by_issue.setdefault(r.issue_id, []).append(r)

        sugs = db.scalars(select(Suggestion)).all()
        sugs_by_issue: dict[int, list[Suggestion]] = {}
        for s in sugs:
            sugs_by_issue.setdefault(s.issue_id, []).append(s)

        out = io.StringIO()
        w = csv.writer(out)
        w.writerow(
            [
                "issue_id",
                "issue_type",
                "severity",
                "status",
                "entity_type",
                "entity_external_id",
                "title",
                "created_at",
                "evidence_json",
                "explanation",
                "explanation_confidence",
                "suggestions_json",
                "review_decisions_json",
            ]
        )
        for i in issues:
            evidence = loads_json(i.evidence_json) or {}
            suggestions = [
                {
                    "action": s.suggested_action,
                    "confidence": float(s.confidence),
                    "eligible": bool(s.eligible_for_auto_suggest),
                    "payload": loads_json(s.suggested_payload_json) or {},
                    "reasoning": s.reasoning,
                }
                for s in sugs_by_issue.get(i.id, [])
            ]
            decisions = [
                {"decision": r.decision, "comment": r.comment, "by": r.decided_by, "at": r.decided_at.isoformat()}
                for r in reviews_by_issue.get(i.id, [])
            ]
            w.writerow(
                [
                    i.id,
                    i.issue_type,
                    i.severity,
                    i.status,
                    i.entity_type,
                    i.entity_external_id,
                    i.title,
                    i.created_at.isoformat(),
                    str(evidence),
                    (i.explanation or "").replace("\n", " ")[:2000],
                    float(i.explanation_confidence),
                    str(suggestions),
                    str(decisions),
                ]
            )

        content = out.getvalue().encode("utf-8")
        filename = f"audit_export_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.csv"
        key = self._docstore.put_bytes(content=content, filename=filename, content_type="text/csv")
        db.add(Document(doc_type="audit_export", filename=filename, content_type="text/csv", s3_key=key, text_content=None))
        db.commit()

        self._audit.record_event(db, event_type="export_audit_csv", actor=actor, payload={"s3Key": key, "filename": filename})
        return content, filename, key

    def export_audit_pdf(self, db: Session, *, actor: str = "local-user") -> tuple[bytes, str, str]:
        issues = db.scalars(select(Issue).order_by(Issue.created_at.desc()).limit(200)).all()
        last_audit = db.scalar(select(AuditEvent).order_by(AuditEvent.id.desc()).limit(1))
        last_hash = last_audit.hash if last_audit else None

        buf = io.BytesIO()
        c = canvas.Canvas(buf, pagesize=letter)
        width, height = letter
        y = height - 72

        c.setFont("Helvetica-Bold", 14)
        c.drawString(72, y, "ERP-Self-Heal Audit Export")
        y -= 18
        c.setFont("Helvetica", 10)
        c.drawString(72, y, f"Generated (UTC): {datetime.utcnow().isoformat(timespec='seconds')}Z")
        y -= 14
        c.drawString(72, y, f"Audit chain last hash: {last_hash or 'N/A'}")
        y -= 18

        c.setFont("Helvetica-Bold", 11)
        c.drawString(72, y, f"Issues included: {len(issues)}")
        y -= 16

        c.setFont("Helvetica", 9)
        for i in issues:
            line = f"#{i.id} [{i.severity}] {i.issue_type} — {i.title}"
            c.drawString(72, y, line[:120])
            y -= 12
            if i.entity_external_id:
                c.drawString(84, y, f"Entity: {i.entity_type} / {i.entity_external_id}")
                y -= 12
            if i.explanation:
                c.drawString(84, y, ("Explanation: " + i.explanation.replace("\n", " "))[:120])
                y -= 12
            y -= 6
            if y < 80:
                c.showPage()
                y = height - 72
                c.setFont("Helvetica", 9)

        c.showPage()
        c.save()
        content = buf.getvalue()

        filename = f"audit_export_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.pdf"
        key = self._docstore.put_bytes(content=content, filename=filename, content_type="application/pdf")
        db.add(Document(doc_type="audit_export", filename=filename, content_type="application/pdf", s3_key=key, text_content=None))
        db.commit()

        self._audit.record_event(db, event_type="export_audit_pdf", actor=actor, payload={"s3Key": key, "filename": filename})
        return content, filename, key
