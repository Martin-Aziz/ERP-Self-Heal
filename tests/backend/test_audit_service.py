"""
Unit tests for AuditService
Tests hash-chain integrity, event recording, and user attribution.
"""
import pytest
import json
from datetime import datetime

from app.services.audit.audit_service import AuditService
from app.models.audit import AuditEvent
from app.models.user import User
from sqlalchemy import select


class TestAuditEventRecording:
    """Test basic audit event recording"""
    
    def test_record_simple_event(self, db):
        """Test that simple event is recorded correctly"""
        service = AuditService()
        
        service.record_event(
            db,
            event_type="test_event",
            actor="test@example.com",
            payload={"action": "test"}
        )
        db.commit()
        
        event = db.scalar(select(AuditEvent).where(AuditEvent.event_type == "test_event"))
        
        assert event is not None
        assert event.event_type == "test_event"
        assert event.actor == "test@example.com"
        assert "action" in event.payload_json
    
    def test_event_with_user_attribution(self, db):
        """Test that user attribution is recorded"""
        user = User(
            auth0_id="auth0|123",
            email="test@example.com",
            roles=["admin"]
        )
        db.add(user)
        db.commit()
        
        service = AuditService()
        service.record_event(
            db,
            event_type="user_action",
            actor=user.email,
            user_id=user.id,
            user_email=user.email,
            payload={"action": "test"}
        )
        db.commit()
        
        event = db.scalar(select(AuditEvent).where(AuditEvent.event_type == "user_action"))
        
        assert event.user_id == user.id
        assert event.user_email == user.email
        assert event.actor == user.email


class TestHashChainIntegrity:
    """Test hash-chain implementation"""
    
    def test_first_event_has_genesis_hash(self, db):
        """Test that first event has 'genesis' as prev_hash"""
        service = AuditService()
        
        service.record_event(
            db,
            event_type="first_event",
            actor="system",
            payload={"note": "first"}
        )
        db.commit()
        
        event = db.scalar(select(AuditEvent).where(AuditEvent.event_type == "first_event"))
        
        assert event.prev_hash == "genesis"
        assert event.hash is not None
        assert len(event.hash) > 0
    
    def test_second_event_chains_to_first(self, db):
        """Test that second event references first event's hash"""
        service = AuditService()
        
        service.record_event(
            db,
            event_type="event_1",
            actor="system",
            payload={"note": "first"}
        )
        db.commit()
        
        first_event = db.scalar(select(AuditEvent).where(AuditEvent.event_type == "event_1"))
        first_hash = first_event.hash
        
        service.record_event(
            db,
            event_type="event_2",
            actor="system",
            payload={"note": "second"}
        )
        db.commit()
        
        second_event = db.scalar(select(AuditEvent).where(AuditEvent.event_type == "event_2"))
        
        assert second_event.prev_hash == first_hash
        assert second_event.hash != first_hash
    
    def test_hash_integrity_verification(self, db):
        """Test that hash chain can be verified"""
        service = AuditService()
        
        # Create chain of 5 events
        for i in range(5):
            service.record_event(
                db,
                event_type=f"event_{i}",
                actor="system",
                payload={"index": i}
            )
            db.commit()
        
        # Verify chain integrity
        events = db.scalars(select(AuditEvent).order_by(AuditEvent.id)).all()
        
        assert events[0].prev_hash == "genesis"
        
        for i in range(1, len(events)):
            assert events[i].prev_hash == events[i-1].hash
    
    def test_tamper_detection(self, db):
        """Test that tampering with payload would break hash chain"""
        import hashlib
        
        service = AuditService()
        
        # Create two events
        service.record_event(
            db,
            event_type="event_1",
            actor="system",
            payload={"amount": 1000}
        )
        db.commit()
        
        first_event = db.scalar(select(AuditEvent).where(AuditEvent.event_type == "event_1"))
        original_hash = first_event.hash
        
        service.record_event(
            db,
            event_type="event_2",
            actor="system",
            payload={"amount": 2000}
        )
        db.commit()
        
        second_event = db.scalar(select(AuditEvent).where(AuditEvent.event_type == "event_2"))
        
        # Simulate tampering with first event's payload
        first_event.payload_json = json.dumps({"amount": 9999})  # Changed!
        db.commit()
        
        # Recompute hash
        recomputed_hash = hashlib.sha256(
            (first_event.prev_hash + first_event.event_type + first_event.payload_json).encode()
        ).hexdigest()
        
        # Hash should NOT match anymore (tamper detected)
        assert recomputed_hash != original_hash
        
        # Second event's prev_hash still points to original hash
        assert second_event.prev_hash == original_hash
        # But chain is now broken!


class TestAuditQueryPerformance:
    """Test audit query patterns"""
    
    def test_query_by_event_type(self, db):
        """Test efficient querying by event_type"""
        service = AuditService()
        
        # Create mix of events
        for i in range(10):
            service.record_event(
                db,
                event_type="issue_created" if i % 2 == 0 else "issue_resolved",
                actor="system",
                payload={"index": i}
            )
            db.commit()
        
        # Query by type
        created_events = db.scalars(
            select(AuditEvent).where(AuditEvent.event_type == "issue_created")
        ).all()
        
        assert len(created_events) == 5
    
    def test_query_by_user(self, db):
        """Test querying events by user_id"""
        user1 = User(auth0_id="auth0|1", email="user1@example.com", roles=["admin"])
        user2 = User(auth0_id="auth0|2", email="user2@example.com", roles=["reviewer"])
        db.add_all([user1, user2])
        db.commit()
        
        service = AuditService()
        
        # User 1 actions
        for i in range(3):
            service.record_event(
                db,
                event_type="action",
                actor=user1.email,
                user_id=user1.id,
                user_email=user1.email,
                payload={"index": i}
            )
            db.commit()
        
        # User 2 actions
        for i in range(2):
            service.record_event(
                db,
                event_type="action",
                actor=user2.email,
                user_id=user2.id,
                user_email=user2.email,
                payload={"index": i}
            )
            db.commit()
        
        # Query by user
        user1_events = db.scalars(
            select(AuditEvent).where(AuditEvent.user_id == user1.id)
        ).all()
        
        assert len(user1_events) == 3
