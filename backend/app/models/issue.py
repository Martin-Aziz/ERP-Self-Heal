from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Float, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Issue(Base):
    __tablename__ = "issues"

    id: Mapped[int] = mapped_column(primary_key=True)

    # Used to keep ingestion/detection idempotent for the same input evidence.
    fingerprint: Mapped[str] = mapped_column(String(128), unique=True, index=True)

    issue_type: Mapped[str] = mapped_column(String(64), index=True)
    severity: Mapped[str] = mapped_column(String(16), default="medium")  # low|medium|high
    status: Mapped[str] = mapped_column(String(16), default="open")  # open|reviewed

    entity_type: Mapped[str] = mapped_column(String(32), index=True)  # invoice|po|payment|vendor|document
    entity_external_id: Mapped[str | None] = mapped_column(String(64), index=True)

    title: Mapped[str] = mapped_column(String(256))
    description: Mapped[str] = mapped_column(Text)
    evidence_json: Mapped[str] = mapped_column(Text)  # JSON string for portability

    explanation: Mapped[str | None] = mapped_column(Text)
    explanation_confidence: Mapped[float] = mapped_column(Float, default=0.0)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

