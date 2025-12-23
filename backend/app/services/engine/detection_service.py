from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.issue import Issue
from app.models.suggestion import Suggestion
from app.services.engine.rules import run_rules
from app.services.llm.llm_service import LlmService
from app.services.suggestions.suggestion_service import SuggestionService
from app.utils.hash_utils import sha256_hex
from app.utils.json_utils import dumps_canonical


class DetectionService:
    def __init__(self) -> None:
        self._llm = LlmService()
        self._suggestions = SuggestionService()

    def run(self, db: Session) -> dict:
        created_issues = 0
        created_suggestions = 0

        findings = run_rules(db)
        for f in findings:
            fingerprint = sha256_hex(dumps_canonical({"t": f["issue_type"], "e": f.get("entity_external_id"), "ev": f.get("evidence")}))
            exists = db.scalar(select(Issue).where(Issue.fingerprint == fingerprint).limit(1))
            if exists:
                continue

            evidence = f.get("evidence") or {}
            explanation = self._llm.explain_issue(db, issue_type=f["issue_type"], title=f["title"], evidence=evidence)
            issue = Issue(
                fingerprint=fingerprint,
                issue_type=f["issue_type"],
                severity=f["severity"],
                status="open",
                entity_type=f["entity_type"],
                entity_external_id=f.get("entity_external_id"),
                title=f["title"],
                description=f["description"],
                evidence_json=dumps_canonical(evidence),
                explanation=explanation.text,
                explanation_confidence=explanation.confidence,
            )
            db.add(issue)
            db.commit()
            db.refresh(issue)
            created_issues += 1

            # Deterministic suggestions
            for draft in self._suggestions.build_suggestions(issue_type=issue.issue_type, evidence=evidence):
                sug = Suggestion(
                    issue_id=issue.id,
                    suggested_action=draft.action,
                    suggested_payload_json=dumps_canonical(draft.payload),
                    reasoning=draft.reasoning,
                    confidence=draft.confidence,
                    eligible_for_auto_suggest=self._suggestions.eligible(draft.confidence),
                )
                db.add(sug)
                created_suggestions += 1
            db.commit()

        return {"createdIssues": created_issues, "createdSuggestions": created_suggestions}
