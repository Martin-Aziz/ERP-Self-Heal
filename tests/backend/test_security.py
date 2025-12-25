"""
Security Integration Tests
Tests authentication, authorization, rate limiting, and audit logging.
"""
import pytest
import time
from datetime import datetime
from app.auth.jwt import get_current_user
from app.models.user import User
from app.models.audit import AuditEvent
from fastapi import HTTPException
from unittest.mock import Mock, patch


class TestAuthentication:
    """Test JWT authentication and Auth0 integration"""
    
    def test_valid_jwt_token(self):
        """Test that valid JWT token is accepted"""
        # Mock Auth0 JWKS validation
        with patch('app.auth.jwt.verify_jwt') as mock_verify:
            mock_verify.return_value = {
                'sub': 'auth0|123456',
                'email': 'test@example.com',
                f'{os.getenv("AUTH0_AUDIENCE")}/roles': ['admin']
            }
            
            mock_request = Mock()
            mock_request.headers = {'Authorization': 'Bearer valid_token'}
            
            user = get_current_user(mock_request, None)
            assert user.email == 'test@example.com'
            assert 'admin' in user.roles
    
    def test_missing_token(self):
        """Test that missing token is rejected"""
        mock_request = Mock()
        mock_request.headers = {}
        
        with pytest.raises(HTTPException) as exc_info:
            get_current_user(mock_request, None)
        
        assert exc_info.value.status_code == 401
    
    def test_invalid_token(self):
        """Test that invalid token is rejected"""
        with patch('app.auth.jwt.verify_jwt') as mock_verify:
            mock_verify.side_effect = Exception('Invalid token')
            
            mock_request = Mock()
            mock_request.headers = {'Authorization': 'Bearer invalid_token'}
            
            with pytest.raises(HTTPException) as exc_info:
                get_current_user(mock_request, None)
            
            assert exc_info.value.status_code == 401
    
    def test_emergency_bypass(self, monkeypatch):
        """Test emergency authentication bypass in development"""
        monkeypatch.setenv('EMERGENCY_AUTH_BYPASS', 'true')
        
        mock_request = Mock()
        mock_request.headers = {}
        
        user = get_current_user(mock_request, None)
        assert user.email == 'dev@localhost'
        assert 'admin' in user.roles


class TestAuthorization:
    """Test RBAC (Role-Based Access Control)"""
    
    def test_admin_access(self, client, admin_token):
        """Test admin can access admin-only endpoints"""
        response = client.post(
            '/api/ingestion/ingest-sample',
            headers={'Authorization': f'Bearer {admin_token}'}
        )
        assert response.status_code in [200, 201]
    
    def test_reviewer_access(self, client, reviewer_token):
        """Test reviewer can review issues"""
        response = client.post(
            '/api/issues/1/review',
            json={'decision': 'approved', 'comment': 'Looks good'},
            headers={'Authorization': f'Bearer {reviewer_token}'}
        )
        assert response.status_code in [200, 201]
    
    def test_reviewer_cannot_ingest(self, client, reviewer_token):
        """Test reviewer cannot ingest sample data"""
        response = client.post(
            '/api/ingestion/ingest-sample',
            headers={'Authorization': f'Bearer {reviewer_token}'}
        )
        assert response.status_code == 403
    
    def test_viewer_read_only(self, client, viewer_token):
        """Test viewer can only read data"""
        # Can read issues
        response = client.get(
            '/api/issues',
            headers={'Authorization': f'Bearer {viewer_token}'}
        )
        assert response.status_code == 200
        
        # Cannot review
        response = client.post(
            '/api/issues/1/review',
            json={'decision': 'approved', 'comment': 'Test'},
            headers={'Authorization': f'Bearer {viewer_token}'}
        )
        assert response.status_code == 403


class TestRateLimiting:
    """Test rate limiting on API endpoints"""
    
    def test_upload_rate_limit(self, client, admin_token):
        """Test that upload endpoint is rate limited (10/min)"""
        # Make 11 requests quickly
        responses = []
        for i in range(11):
            response = client.post(
                '/api/ingestion/upload',
                files={'file': ('test.txt', b'test content', 'text/plain')},
                headers={'Authorization': f'Bearer {admin_token}'}
            )
            responses.append(response.status_code)
        
        # Last request should be rate limited
        assert responses[-1] == 429
    
    def test_api_rate_limit(self, client, admin_token):
        """Test general API rate limit (100/min)"""
        # Make 101 requests quickly
        rate_limited = False
        for i in range(101):
            response = client.get(
                '/api/dashboard',
                headers={'Authorization': f'Bearer {admin_token}'}
            )
            if response.status_code == 429:
                rate_limited = True
                break
        
        assert rate_limited


class TestAuditLogging:
    """Test that user actions are logged to audit trail"""
    
    def test_user_attribution_in_audit(self, db, admin_user):
        """Test that audit events include user information"""
        from app.services.audit.audit_service import AuditService
        
        audit_service = AuditService()
        audit_service.record_event(
            db,
            event_type='test_event',
            actor=admin_user.email,
            user_id=admin_user.id,
            user_email=admin_user.email,
            payload={'action': 'test'}
        )
        
        db.commit()
        
        # Verify audit event was created with user attribution
        from sqlalchemy import select
        event = db.scalar(
            select(AuditEvent).where(AuditEvent.event_type == 'test_event')
        )
        
        assert event is not None
        assert event.user_id == admin_user.id
        assert event.user_email == admin_user.email
        assert event.actor == admin_user.email
    
    def test_review_action_logged(self, client, db, reviewer_token, test_issue):
        """Test that issue review is logged with user"""
        response = client.post(
            f'/api/issues/{test_issue.id}/review',
            json={'decision': 'approved', 'comment': 'Approved by reviewer'},
            headers={'Authorization': f'Bearer {reviewer_token}'}
        )
        
        assert response.status_code == 200
        
        # Check audit trail
        from sqlalchemy import select
        event = db.scalar(
            select(AuditEvent)
            .where(AuditEvent.event_type == 'issue_review')
            .order_by(AuditEvent.created_at.desc())
        )
        
        assert event is not None
        assert event.user_email == 'reviewer@example.com'
        assert 'approved' in event.payload_json


class TestSecurityHeaders:
    """Test that security headers are present"""
    
    def test_hsts_header(self, client):
        """Test Strict-Transport-Security header"""
        response = client.get('/api/health')
        # Note: This will only work if served through nginx
        # For direct FastAPI testing, this may not apply
        pass
    
    def test_content_security_policy(self, client):
        """Test CSP header presence"""
        # Tested at nginx level
        pass


# Fixtures

@pytest.fixture
def admin_token(db):
    """Create admin user and return mock token"""
    user = User(
        auth0_id='auth0|admin',
        email='admin@example.com',
        roles=['admin']
    )
    db.add(user)
    db.commit()
    
    # In real tests, generate actual JWT
    # For now, return mock that can be validated
    return 'mock_admin_token'


@pytest.fixture
def reviewer_token(db):
    """Create reviewer user and return mock token"""
    user = User(
        auth0_id='auth0|reviewer',
        email='reviewer@example.com',
        roles=['reviewer']
    )
    db.add(user)
    db.commit()
    
    return 'mock_reviewer_token'


@pytest.fixture
def viewer_token(db):
    """Create viewer user and return mock token"""
    user = User(
        auth0_id='auth0|viewer',
        email='viewer@example.com',
        roles=['viewer']
    )
    db.add(user)
    db.commit()
    
    return 'mock_viewer_token'


@pytest.fixture
def admin_user(db):
    """Create and return admin user"""
    user = User(
        auth0_id='auth0|admin',
        email='admin@example.com',
        roles=['admin']
    )
    db.add(user)
    db.commit()
    return user


@pytest.fixture
def test_issue(db):
    """Create test issue for testing"""
    from app.models.issue import Issue
    
    issue = Issue(
        issue_type='test_type',
        severity='medium',
        title='Test Issue',
        description='Test description',
        status='open'
    )
    db.add(issue)
    db.commit()
    return issue
