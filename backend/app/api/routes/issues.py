from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.issue import Issue
from app.models.review import ReviewDecision
from app.models.suggestion import Suggestion
from app.schemas.issues import IssueDetail, IssueListItem, ReviewIn, ReviewDecisionOut, SuggestionOut
from app.services.audit.audit_service import AuditService
from app.utils.json_utils import loads_json


router = APIRouter(prefix="/issues")


@router.get("")
def list_issues(db: Session = Depends(get_db)) -> dict:
    items = db.scalars(select(Issue).order_by(Issue.created_at.desc()).limit(500)).all()
    out = [
        IssueListItem(
            id=i.id,
            issueType=i.issue_type,
            severity=i.severity,
            status=i.status,
            title=i.title,
            createdAt=i.created_at,
        )
        for i in items
    ]
    return {"items": [o.model_dump() for o in out], "total": len(out)}


@router.get("/{issue_id}")
def get_issue(issue_id: int, db: Session = Depends(get_db)) -> dict:
    issue = db.scalar(select(Issue).where(Issue.id == issue_id).limit(1))
    if not issue:
        raise HTTPException(status_code=404, detail="Issue not found")

    sugs = db.scalars(select(Suggestion).where(Suggestion.issue_id == issue.id)).all()
    reviews = db.scalars(select(ReviewDecision).where(ReviewDecision.issue_id == issue.id).order_by(ReviewDecision.decided_at.desc())).all()

    detail = IssueDetail(
        id=issue.id,
        issueType=issue.issue_type,
        severity=issue.severity,
        status=issue.status,
        entityType=issue.entity_type,
        entityExternalId=issue.entity_external_id,
        title=issue.title,
        description=issue.description,
        evidence=loads_json(issue.evidence_json) or {},
        explanation=issue.explanation,
        explanationConfidence=float(issue.explanation_confidence),
        createdAt=issue.created_at,
        suggestions=[
            SuggestionOut(
                id=s.id,
                suggestedAction=s.suggested_action,
                suggestedPayload=loads_json(s.suggested_payload_json) or {},
                reasoning=s.reasoning,
                confidence=float(s.confidence),
                eligibleForAutoSuggest=bool(s.eligible_for_auto_suggest),
            )
            for s in sugs
        ],
        reviews=[
            ReviewDecisionOut(
                id=r.id,
                decision=r.decision,
                comment=r.comment,
                decidedBy=r.decided_by,
                decidedAt=r.decided_at,
            )
            for r in reviews
        ],
    )
    return detail.model_dump()


@router.post("/{issue_id}/review")
def review_issue(issue_id: int, body: ReviewIn, db: Session = Depends(get_db)) -> dict:
    issue = db.scalar(select(Issue).where(Issue.id == issue_id).limit(1))
    if not issue:
        raise HTTPException(status_code=404, detail="Issue not found")

    if body.decision not in ("approve", "reject"):
        raise HTTPException(status_code=400, detail="decision must be approve|reject")

    decided_by = body.decidedBy or "local-user"
    decision = ReviewDecision(issue_id=issue.id, decision=body.decision, comment=body.comment, decided_by=decided_by)
    db.add(decision)
    issue.status = "reviewed"
    db.commit()
    db.refresh(decision)

    AuditService().record_event(
        db,
        event_type="review_decision",
        actor=decided_by,
        payload={"issueId": issue.id, "decision": body.decision, "comment": body.comment},
    )

    return {"id": decision.id, "issueId": issue.id, "decision": decision.decision, "comment": decision.comment}

