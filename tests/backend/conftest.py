import os
import sys
from pathlib import Path
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool

# Ensure `import app...` resolves to `backend/app` during test collection.
backend_path = str(Path(__file__).resolve().parents[2] / "backend")
if backend_path not in sys.path:
    sys.path.insert(0, backend_path)

# Use SQLite + local docstore for fast, deterministic tests.
os.environ.setdefault("DATABASE_URL", "sqlite+pysqlite:///:memory:")
os.environ.setdefault("DOCSTORE_LOCAL_ROOT", "/tmp/erp-self-heal-test-docstore")
os.environ.setdefault("S3_ENDPOINT_URL", "")
os.environ.setdefault("S3_ACCESS_KEY_ID", "")
os.environ.setdefault("S3_SECRET_ACCESS_KEY", "")
os.environ.setdefault("S3_BUCKET", "erp-self-heal")
os.environ.setdefault("LLM_PROVIDER", "stub")
os.environ.setdefault("CONFIDENCE_THRESHOLD", "0.85")
os.environ.setdefault("EMERGENCY_AUTH_BYPASS", "true")  # Enable for tests


def pytest_configure():
    """Test-wide initialization"""
    # Ensure test docstore directory exists
    os.makedirs("/tmp/erp-self-heal-test-docstore", exist_ok=True)


@pytest.fixture(scope="function")
def db():
    """
    Provide a clean database session for each test.
    Uses in-memory SQLite with StaticPool for thread safety.
    """
    from app.db.base import Base
    
    # Create in-memory SQLite engine
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    
    # Create all tables
    Base.metadata.create_all(engine)
    
    # Create session factory
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    
    # Create session
    session = SessionLocal()
    
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(engine)


@pytest.fixture
def admin_user(db):
    """Create and return an admin user"""
    from app.models.user import User
    
    user = User(
        auth0_id="auth0|test-admin",
        email="admin@example.com",
        roles=["admin"]
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@pytest.fixture
def reviewer_user(db):
    """Create and return a reviewer user"""
    from app.models.user import User
    
    user = User(
        auth0_id="auth0|test-reviewer",
        email="reviewer@example.com",
        roles=["reviewer"]
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@pytest.fixture
def viewer_user(db):
    """Create and return a viewer user"""
    from app.models.user import User
    
    user = User(
        auth0_id="auth0|test-viewer",
        email="viewer@example.com",
        roles=["viewer"]
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@pytest.fixture
def sample_vendor(db):
    """Create and return a sample vendor"""
    from app.models.vendor import Vendor
    
    vendor = Vendor(
        name="Test Vendor Inc",
        vendor_code="VEND-001",
        email="vendor@example.com",
        phone="+1-555-0100"
    )
    db.add(vendor)
    db.commit()
    db.refresh(vendor)
    return vendor


@pytest.fixture
def sample_purchase_order(db, sample_vendor):
    """Create and return a sample purchase order"""
    from app.models.purchase_order import PurchaseOrder
    from decimal import Decimal
    from datetime import datetime
    
    po = PurchaseOrder(
        po_number="PO-2025-001",
        vendor_id=sample_vendor.id,
        total_amount=Decimal("10000.00"),
        currency="USD",
        po_date=datetime(2025, 1, 1),
        due_date=datetime(2025, 2, 1)
    )
    db.add(po)
    db.commit()
    db.refresh(po)
    return po


@pytest.fixture
def sample_invoice(db, sample_vendor, sample_purchase_order):
    """Create and return a sample invoice"""
    from app.models.invoice import Invoice
    from decimal import Decimal
    from datetime import datetime
    
    invoice = Invoice(
        invoice_number="INV-2025-001",
        vendor_id=sample_vendor.id,
        po_number=sample_purchase_order.po_number,
        total_amount=Decimal("10000.00"),
        currency="USD",
        invoice_date=datetime(2025, 1, 15),
        due_date=datetime(2025, 2, 15),
        payment_status="unpaid"
    )
    db.add(invoice)
    db.commit()
    db.refresh(invoice)
    return invoice


@pytest.fixture
def sample_issue(db, sample_invoice):
    """Create and return a sample issue"""
    from app.models.issue import Issue
    
    issue = Issue(
        issue_type="invoice_amount_mismatch_po",
        severity="high",
        title="Invoice amount mismatch",
        description="Invoice amount differs from PO",
        entity_type="invoice",
        entity_id=sample_invoice.id,
        status="open",
        evidence={
            "invoice_amount": "10000.00",
            "po_amount": "9500.00"
        }
    )
    db.add(issue)
    db.commit()
    db.refresh(issue)
    return issue


@pytest.fixture
def admin_user_token(monkeypatch):
    """Mock JWT token for admin user (emergency bypass enabled)"""
    monkeypatch.setenv("EMERGENCY_AUTH_BYPASS", "true")
    return "mock_admin_token"


@pytest.fixture
def reviewer_user_token(monkeypatch):
    """Mock JWT token for reviewer user"""
    monkeypatch.setenv("EMERGENCY_AUTH_BYPASS", "true")
    return "mock_reviewer_token"


@pytest.fixture
def viewer_user_token(monkeypatch):
    """Mock JWT token for viewer user"""
    monkeypatch.setenv("EMERGENCY_AUTH_BYPASS", "true")
    return "mock_viewer_token"

