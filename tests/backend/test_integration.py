"""
Integration tests for complete workflows
Tests end-to-end user journeys through the system.
"""
import pytest
from decimal import Decimal
from datetime import datetime
from fastapi.testclient import TestClient

from app.main import app
from app.models.user import User


client = TestClient(app)


class TestIngestionToDetectionWorkflow:
    """Test complete ingestion → detection → suggestion flow"""
    
    def test_sample_data_ingestion_creates_issues(self, db, admin_user_token):
        """Test that ingesting sample data creates detectable issues"""
        # Ingest sample data
        response = client.post(
            "/api/ingestion/ingest-sample",
            headers={"Authorization": f"Bearer {admin_user_token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        
        # Should have generated data
        assert "generated" in data
        assert data["generated"]["vendors"] > 0
        assert data["generated"]["invoices"] > 0
        
        # Should have detected issues
        assert "detection" in data
        assert data["detection"]["issues_found"] > 0
        assert data["detection"]["suggestions_generated"] > 0
    
    def test_upload_file_triggers_detection(self, db, admin_user_token):
        """Test that uploading file triggers detection"""
        # Create CSV content
        csv_content = """invoice_number,vendor_code,total_amount,currency,invoice_date
INV-001,V001,1000.00,USD,2025-01-01
INV-002,V001,1500.00,EUR,2025-01-02"""
        
        response = client.post(
            "/api/ingestion/upload",
            headers={"Authorization": f"Bearer {admin_user_token}"},
            files={"file": ("test.csv", csv_content, "text/csv")}
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["status"] == "ok"
        assert "ingested" in data


class TestIssueReviewWorkflow:
    """Test issue review and decision making"""
    
    def test_complete_review_workflow(self, db, admin_user_token, reviewer_user_token):
        """Test creating issue, generating suggestions, and reviewing"""
        # 1. Ingest sample data
        response = client.post(
            "/api/ingestion/ingest-sample",
            headers={"Authorization": f"Bearer {admin_user_token}"}
        )
        assert response.status_code == 200
        
        # 2. List issues
        response = client.get(
            "/api/issues",
            headers={"Authorization": f"Bearer {admin_user_token}"}
        )
        assert response.status_code == 200
        issues = response.json()
        assert len(issues) > 0
        
        issue_id = issues[0]["id"]
        
        # 3. Get issue detail
        response = client.get(
            f"/api/issues/{issue_id}",
            headers={"Authorization": f"Bearer {admin_user_token}"}
        )
        assert response.status_code == 200
        issue_detail = response.json()
        
        assert "issue" in issue_detail
        assert "suggestions" in issue_detail
        assert "reviews" in issue_detail
        
        # 4. Review issue (as reviewer)
        response = client.post(
            f"/api/issues/{issue_id}/review",
            headers={"Authorization": f"Bearer {reviewer_user_token}"},
            json={
                "decision": "approved",
                "comment": "Verified with vendor, amount is correct"
            }
        )
        assert response.status_code == 200
        
        # 5. Verify review was recorded
        response = client.get(
            f"/api/issues/{issue_id}",
            headers={"Authorization": f"Bearer {admin_user_token}"}
        )
        issue_detail = response.json()
        
        assert len(issue_detail["reviews"]) > 0
        assert issue_detail["reviews"][0]["decision"] == "approved"
    
    def test_viewer_cannot_review(self, db, viewer_user_token):
        """Test that viewer role cannot submit reviews"""
        # Try to review as viewer
        response = client.post(
            "/api/issues/1/review",
            headers={"Authorization": f"Bearer {viewer_user_token}"},
            json={"decision": "approved", "comment": "Test"}
        )
        
        assert response.status_code == 403


class TestAuditExportWorkflow:
    """Test audit trail and export functionality"""
    
    def test_actions_create_audit_trail(self, db, admin_user_token):
        """Test that user actions are recorded in audit trail"""
        from app.models.audit import AuditEvent
        from sqlalchemy import select
        
        # Perform action
        response = client.post(
            "/api/ingestion/ingest-sample",
            headers={"Authorization": f"Bearer {admin_user_token}"}
        )
        assert response.status_code == 200
        
        # Check audit trail
        events = db.scalars(
            select(AuditEvent)
            .where(AuditEvent.event_type == "ingestion_sample")
            .order_by(AuditEvent.created_at.desc())
        ).all()
        
        assert len(events) > 0
        latest = events[0]
        assert latest.user_email == "admin@example.com"  # From fixture
    
    def test_export_csv_includes_audit_data(self, db, admin_user_token):
        """Test that CSV export includes audit information"""
        response = client.post(
            "/api/exports/audit.csv",
            headers={"Authorization": f"Bearer {admin_user_token}"}
        )
        
        assert response.status_code == 200
        assert response.headers["content-type"] == "text/csv; charset=utf-8"
        
        # Check CSV content
        content = response.content.decode("utf-8")
        assert "event_type" in content
        assert "actor" in content
    
    def test_export_pdf_generates_valid_file(self, db, admin_user_token):
        """Test that PDF export generates valid PDF"""
        response = client.post(
            "/api/exports/audit.pdf",
            headers={"Authorization": f"Bearer {admin_user_token}"}
        )
        
        assert response.status_code == 200
        assert response.headers["content-type"] == "application/pdf"
        
        # Check PDF magic bytes
        content = response.content
        assert content.startswith(b"%PDF-")


class TestDashboardWorkflow:
    """Test dashboard aggregations and metrics"""
    
    def test_dashboard_shows_correct_metrics(self, db, admin_user_token):
        """Test that dashboard calculates correct KPIs"""
        # Ingest sample data first
        response = client.post(
            "/api/ingestion/ingest-sample",
            headers={"Authorization": f"Bearer {admin_user_token}"}
        )
        assert response.status_code == 200
        
        # Get dashboard
        response = client.get(
            "/api/dashboard",
            headers={"Authorization": f"Bearer {admin_user_token}"}
        )
        assert response.status_code == 200
        
        dashboard = response.json()
        
        # Verify structure
        assert "kpis" in dashboard
        assert "trend" in dashboard
        assert "recentIssues" in dashboard
        
        # Verify KPIs
        kpis = dashboard["kpis"]
        assert "openIssues" in kpis
        assert "estimatedHoursSaved" in kpis
        assert "estimatedCostAvoided" in kpis
        
        # Should have open issues
        assert kpis["openIssues"] > 0


class TestAuthenticationIntegration:
    """Test authentication flow integration"""
    
    def test_unauthenticated_request_rejected(self):
        """Test that requests without token are rejected"""
        response = client.get("/api/dashboard")
        
        # Should be 401 or redirect to login
        assert response.status_code in [401, 403]
    
    def test_invalid_token_rejected(self):
        """Test that invalid tokens are rejected"""
        response = client.get(
            "/api/dashboard",
            headers={"Authorization": "Bearer invalid_token"}
        )
        
        assert response.status_code in [401, 403]
    
    def test_valid_token_accepted(self, admin_user_token):
        """Test that valid tokens are accepted"""
        response = client.get(
            "/api/dashboard",
            headers={"Authorization": f"Bearer {admin_user_token}"}
        )
        
        assert response.status_code == 200


# Fixtures

@pytest.fixture
def admin_user(db):
    """Create admin user"""
    user = User(
        auth0_id="auth0|admin",
        email="admin@example.com",
        roles=["admin"]
    )
    db.add(user)
    db.commit()
    return user


@pytest.fixture
def reviewer_user(db):
    """Create reviewer user"""
    user = User(
        auth0_id="auth0|reviewer",
        email="reviewer@example.com",
        roles=["reviewer"]
    )
    db.add(user)
    db.commit()
    return user


@pytest.fixture
def viewer_user(db):
    """Create viewer user"""
    user = User(
        auth0_id="auth0|viewer",
        email="viewer@example.com",
        roles=["viewer"]
    )
    db.add(user)
    db.commit()
    return user


@pytest.fixture
def admin_user_token(admin_user, monkeypatch):
    """Create mock JWT token for admin user"""
    # In real tests, generate actual JWT
    # For now, enable emergency bypass
    monkeypatch.setenv("EMERGENCY_AUTH_BYPASS", "true")
    return "mock_admin_token"


@pytest.fixture
def reviewer_user_token(reviewer_user, monkeypatch):
    """Create mock JWT token for reviewer user"""
    monkeypatch.setenv("EMERGENCY_AUTH_BYPASS", "true")
    return "mock_reviewer_token"


@pytest.fixture
def viewer_user_token(viewer_user, monkeypatch):
    """Create mock JWT token for viewer user"""
    monkeypatch.setenv("EMERGENCY_AUTH_BYPASS", "true")
    return "mock_viewer_token"
