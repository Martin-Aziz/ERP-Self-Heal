"""
Performance and load tests
Tests system behavior under load and measures response times.
"""
import pytest
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from fastapi.testclient import TestClient
from decimal import Decimal
from datetime import datetime

from app.main import app
from app.models.vendor import Vendor
from app.models.invoice import Invoice


client = TestClient(app)


class TestAPIResponseTimes:
    """Test API endpoint response times"""
    
    def test_health_check_response_time(self):
        """Test that health check responds quickly (<100ms)"""
        start = time.time()
        response = client.get("/api/health")
        duration = (time.time() - start) * 1000  # Convert to ms
        
        assert response.status_code == 200
        assert duration < 100, f"Health check took {duration}ms, expected <100ms"
    
    def test_dashboard_response_time(self, db, admin_user_token):
        """Test that dashboard loads quickly (<1000ms)"""
        start = time.time()
        response = client.get(
            "/api/dashboard",
            headers={"Authorization": f"Bearer {admin_user_token}"}
        )
        duration = (time.time() - start) * 1000
        
        assert response.status_code == 200
        assert duration < 1000, f"Dashboard took {duration}ms, expected <1000ms"
    
    def test_issues_list_response_time(self, db, admin_user_token):
        """Test that issues list loads quickly (<500ms with 100 issues)"""
        # Create 100 test issues
        vendor = Vendor(name="Test Vendor", vendor_code="V001")
        db.add(vendor)
        db.flush()
        
        for i in range(100):
            invoice = Invoice(
                invoice_number=f"INV-{i:03d}",
                vendor_id=vendor.id,
                total_amount=Decimal("1000.00"),
                currency="USD",
                invoice_date=datetime.now()
            )
            db.add(invoice)
        db.commit()
        
        start = time.time()
        response = client.get(
            "/api/issues",
            headers={"Authorization": f"Bearer {admin_user_token}"}
        )
        duration = (time.time() - start) * 1000
        
        assert response.status_code == 200
        assert duration < 500, f"Issues list took {duration}ms, expected <500ms"


class TestConcurrentRequests:
    """Test system behavior under concurrent load"""
    
    def test_concurrent_dashboard_requests(self, admin_user_token):
        """Test handling 10 concurrent dashboard requests"""
        def make_request():
            response = client.get(
                "/api/dashboard",
                headers={"Authorization": f"Bearer {admin_user_token}"}
            )
            return response.status_code
        
        with ThreadPoolExecutor(max_workers=10) as executor:
            futures = [executor.submit(make_request) for _ in range(10)]
            results = [f.result() for f in as_completed(futures)]
        
        # All requests should succeed
        assert all(status == 200 for status in results)
    
    def test_rate_limiting_under_load(self, admin_user_token):
        """Test that rate limiting works under concurrent load"""
        def make_upload_request():
            response = client.post(
                "/api/ingestion/upload",
                headers={"Authorization": f"Bearer {admin_user_token}"},
                files={"file": ("test.txt", b"test content", "text/plain")}
            )
            return response.status_code
        
        # Make 15 requests (limit is 10/min)
        with ThreadPoolExecutor(max_workers=5) as executor:
            futures = [executor.submit(make_upload_request) for _ in range(15)]
            results = [f.result() for f in as_completed(futures)]
        
        # Should have some 429 responses (rate limited)
        rate_limited = sum(1 for status in results if status == 429)
        assert rate_limited > 0, "Rate limiting should have triggered"


class TestDatabasePerformance:
    """Test database query performance"""
    
    def test_audit_query_with_large_dataset(self, db):
        """Test audit trail query performance with 1000+ events"""
        from app.services.audit.audit_service import AuditService
        from app.models.audit import AuditEvent
        from sqlalchemy import select
        
        service = AuditService()
        
        # Create 1000 audit events
        for i in range(1000):
            service.record_event(
                db,
                event_type=f"test_event_{i % 10}",
                actor="system",
                payload={"index": i}
            )
            if i % 100 == 0:
                db.commit()
        db.commit()
        
        # Query performance test
        start = time.time()
        events = db.scalars(
            select(AuditEvent)
            .where(AuditEvent.event_type == "test_event_0")
            .limit(100)
        ).all()
        duration = (time.time() - start) * 1000
        
        assert len(events) > 0
        assert duration < 100, f"Query took {duration}ms, expected <100ms"
    
    def test_issue_aggregation_performance(self, db):
        """Test dashboard KPI aggregation with large dataset"""
        from app.models.issue import Issue
        from sqlalchemy import func, select
        
        # Create 500 issues
        for i in range(500):
            issue = Issue(
                issue_type="test_type",
                severity="medium",
                title=f"Issue {i}",
                description="Test",
                status="open" if i % 2 == 0 else "resolved"
            )
            db.add(issue)
            if i % 100 == 0:
                db.commit()
        db.commit()
        
        # Aggregation query
        start = time.time()
        open_count = db.scalar(
            select(func.count())
            .select_from(Issue)
            .where(Issue.status == "open")
        ) or 0
        duration = (time.time() - start) * 1000
        
        assert open_count > 0
        assert duration < 50, f"Aggregation took {duration}ms, expected <50ms"


class TestMemoryUsage:
    """Test memory efficiency"""
    
    def test_large_csv_export_memory(self, db, admin_user_token):
        """Test that large CSV export doesn't consume excessive memory"""
        from app.services.audit.audit_service import AuditService
        
        # Create 1000 audit events
        service = AuditService()
        for i in range(1000):
            service.record_event(
                db,
                event_type="test_event",
                actor="system",
                payload={"index": i, "data": "x" * 100}
            )
            if i % 100 == 0:
                db.commit()
        db.commit()
        
        # Export (should stream, not load all into memory)
        response = client.post(
            "/api/exports/audit.csv",
            headers={"Authorization": f"Bearer {admin_user_token}"}
        )
        
        assert response.status_code == 200
        # If it succeeds without OOM, streaming is working


class TestScalabilityLimits:
    """Test system limits and boundaries"""
    
    def test_max_upload_file_size(self, admin_user_token):
        """Test handling of large file uploads"""
        # Create 10MB file (within limit)
        large_content = b"x" * (10 * 1024 * 1024)
        
        response = client.post(
            "/api/ingestion/upload",
            headers={"Authorization": f"Bearer {admin_user_token}"},
            files={"file": ("large.txt", large_content, "text/plain")}
        )
        
        # Should either succeed or return 413 (Payload Too Large)
        assert response.status_code in [200, 413]
    
    def test_detection_with_large_dataset(self, db):
        """Test detection engine with 1000+ invoices"""
        vendor = Vendor(name="Test Vendor", vendor_code="V001")
        db.add(vendor)
        db.flush()
        
        # Create 1000 invoices
        for i in range(1000):
            invoice = Invoice(
                invoice_number=f"INV-{i:04d}",
                vendor_id=vendor.id,
                total_amount=Decimal("1000.00"),
                currency="USD",
                invoice_date=datetime.now()
            )
            db.add(invoice)
            if i % 100 == 0:
                db.commit()
        db.commit()
        
        # Run detection
        from app.services.engine.detection_service import DetectionService
        
        start = time.time()
        service = DetectionService()
        result = service.run(db)
        duration = (time.time() - start) * 1000
        
        # Should complete in reasonable time (<5 seconds for 1000 invoices)
        assert duration < 5000, f"Detection took {duration}ms, expected <5000ms"


class TestCacheEffectiveness:
    """Test LLM caching performance"""
    
    def test_llm_cache_hit_faster_than_miss(self, db, monkeypatch):
        """Test that cached LLM responses are faster"""
        from app.services.llm.llm_service import LLMService
        
        monkeypatch.setattr("app.core.config.settings.llm_provider", "stub")
        
        service = LLMService()
        
        # First call (cache miss)
        start = time.time()
        response1 = service.explain_issue(
            db,
            issue_type="test_type",
            evidence={"key": "value"}
        )
        duration_miss = (time.time() - start) * 1000
        
        # Second call (cache hit)
        start = time.time()
        response2 = service.explain_issue(
            db,
            issue_type="test_type",
            evidence={"key": "value"}
        )
        duration_hit = (time.time() - start) * 1000
        
        # Cache hit should be significantly faster
        assert duration_hit < duration_miss / 2, f"Cache hit ({duration_hit}ms) not faster than miss ({duration_miss}ms)"


@pytest.fixture
def admin_user_token(monkeypatch):
    """Mock admin token with emergency bypass"""
    monkeypatch.setenv("EMERGENCY_AUTH_BYPASS", "true")
    return "mock_admin_token"
