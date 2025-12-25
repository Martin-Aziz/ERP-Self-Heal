from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.audit import AuditEvent
from app.utils.hash_utils import sha256_hex
from app.utils.json_utils import dumps_canonical


class AuditService:
    """Append-only audit log with a simple hash chain.

    This is designed for audit readiness: each event hashes its payload + previous hash.
    """

    def record_event(
        self,
        db: Session,
        *,
        event_type: str,
        payload: dict,
        actor: str = "local-user",
        user_id: int | None = None,
        user_email: str | None = None,
    ) -> AuditEvent:
        """
        Record an audit event in the hash chain.
        
        Args:
            db: Database session
            event_type: Type of event (e.g., "review_decision", "issue_created")
            payload: Event data (will be canonically serialized)
            actor: Human-readable actor name (defaults to "local-user")
            user_id: Authenticated user ID (for attribution)
            user_email: Authenticated user email (for readability)
        
        Returns:
            Created AuditEvent
        """
        prev = db.scalar(select(AuditEvent).order_by(AuditEvent.id.desc()).limit(1))
        prev_hash = prev.hash if prev else None

        canonical_payload = dumps_canonical(payload)
        hash_input = dumps_canonical({"prev": prev_hash, "type": event_type, "actor": actor, "payload": payload})
        event_hash = sha256_hex(hash_input)

        ev = AuditEvent(
            event_type=event_type,
            actor=actor,
            user_id=user_id,
            user_email=user_email,
            payload_json=canonical_payload,
            prev_hash=prev_hash,
            hash=event_hash,
        )
        db.add(ev)
        db.commit()
        db.refresh(ev)
        return ev
