from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session
from rapidfuzz import fuzz

from app.models.vendor import Vendor
from app.services.normalization.text_normalization import normalize_vendor_name


class EntityResolutionService:
    """Very small MVP entity resolution.

    Matches vendors by normalized name with fuzzy scoring.
    """

    def get_or_create_vendor(self, db: Session, *, vendor_name: str, external_id: str | None = None) -> Vendor:
        normalized = normalize_vendor_name(vendor_name)

        if external_id:
            existing = db.scalar(select(Vendor).where(Vendor.external_id == external_id))
            if existing:
                return existing

        candidates = db.scalars(select(Vendor).limit(500)).all()
        best: tuple[int, Vendor] | None = None
        for v in candidates:
            score = fuzz.token_sort_ratio(normalized, v.normalized_name)
            if best is None or score > best[0]:
                best = (score, v)

        if best and best[0] >= 92:
            return best[1]

        v = Vendor(external_id=external_id, name=vendor_name, normalized_name=normalized, tax_id=None)
        db.add(v)
        db.commit()
        db.refresh(v)
        return v
