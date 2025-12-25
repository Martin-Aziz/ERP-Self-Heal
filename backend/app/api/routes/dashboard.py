from __future__ import annotations

from datetime import datetime, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth.jwt import get_current_user
from app.models.user import User
from app.db.session import get_db
from app.models.issue import Issue


router = APIRouter(prefix="/dashboard")


@router.get("")
def dashboard(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    open_issues = db.scalar(select(func.count()).select_from(Issue).where(Issue.status == "open")) or 0

    # ROI heuristics (simple + deterministic for MVP).
    hours_per_type = {
        "invoice_amount_mismatch_po": 1.5,
        "duplicate_invoice": 2.0,
        "currency_mismatch": 1.0,
        "missing_approval_document": 1.0,
        "paid_invoice_missing_paid_date": 0.75,
        "unpaid_invoice_has_paid_date": 0.75,
    }
    hourly_rate = 75.0

    all_open = db.scalars(select(Issue).where(Issue.status == "open")).all()
    hours_saved = sum(hours_per_type.get(i.issue_type, 0.5) for i in all_open)
    cost_avoided = round(hours_saved * hourly_rate, 2)

    # Monthly trend (last 6 months). SQLite fallback keeps tests simple.
    since = datetime.utcnow() - timedelta(days=180)
    dialect = db.get_bind().dialect.name
    if dialect == "postgresql":
        month_trunc = func.date_trunc("month", Issue.created_at).label("month_trunc")
        trend_rows = db.execute(
            select(month_trunc, func.count())
            .where(Issue.created_at >= since)
            .group_by(month_trunc)
            .order_by(month_trunc)
        ).all()
        trend = [{"month": str(r[0].date()), "issueCount": int(r[1])} for r in trend_rows]
    else:
        # MVP fallback: group in Python by YYYY-MM
        rows = db.scalars(select(Issue).where(Issue.created_at >= since)).all()
        counts: dict[str, int] = {}
        for i in rows:
            k = i.created_at.strftime("%Y-%m")
            counts[k] = counts.get(k, 0) + 1
        trend = [{"month": k + "-01", "issueCount": v} for k, v in sorted(counts.items())]

    recent = db.scalars(select(Issue).order_by(Issue.created_at.desc()).limit(10)).all()
    recent_issues = [{"id": i.id, "issueType": i.issue_type, "severity": i.severity, "title": i.title} for i in recent]

    return {
        "kpis": {"openIssues": int(open_issues), "estimatedHoursSaved": float(hours_saved), "estimatedCostAvoided": float(cost_avoided)},
        "trend": trend,
        "recentIssues": recent_issues,
    }
