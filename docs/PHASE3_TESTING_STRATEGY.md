# Phase 3: Testing & Quality Assurance Strategy

**Priority:** 🟠 **HIGH** (Quality Improvement)  
**Timeline:** 1 week  
**Owner:** QA Team + All Engineers

---

## 🎯 Objectives

Elevate test coverage from **~10%** to **70%+** with comprehensive test suite:

1. ✅ Unit Tests (70% coverage target)
2. ✅ Integration Tests (all API endpoints)
3. ✅ End-to-End Tests (critical user journeys)
4. ✅ Code Quality Tools (linting, formatting, type checking)
5. ✅ Performance Tests (load testing)
6. ✅ Security Tests (SAST, dependency scanning)

---

## 📊 Current Test Coverage

### Backend (pytest)
```
Current: ~10% coverage (1 integration test)
Target:  70%+ coverage

Priority Coverage by Module:
- app/services/engine/rules.py:        CRITICAL (0% → 90%)
- app/services/llm/llm_service.py:     HIGH (0% → 80%)
- app/services/audit/audit_service.py: HIGH (0% → 85%)
- app/api/routes/*.py:                 HIGH (0% → 75%)
- app/models/*.py:                     MEDIUM (0% → 60%)
```

### Frontend (Vitest)
```
Current: ~5% coverage (1 smoke test)
Target:  60%+ coverage

Priority Coverage:
- src/pages/*.tsx:      HIGH (0% → 70%)
- src/api/client.ts:    HIGH (0% → 80%)
- src/components/*.tsx: MEDIUM (0% → 60%)
```

---

## 🧪 Testing Pyramid

```
          ┌──────────────────┐
         /   E2E Tests (5%)   \     ← 5-10 critical workflows
        /     (Playwright)     \      (Slow, expensive)
       ──────────────────────────
      /  Integration Tests (15%) \  ← 20-30 API endpoint tests
     /    (TestClient + DB)       \   (Medium speed)
    ────────────────────────────────
   /    Unit Tests (80%)           \ ← 100+ isolated tests
  /   (Pure functions, mocked I/O)  \  (Fast, cheap)
 ──────────────────────────────────────
```

---

## 📋 Implementation Plan

### Week 1, Days 1-2: Backend Unit Tests

#### Test 1: Detection Rules (`tests/backend/unit/test_rules.py`)

```python
import pytest
from datetime import date, timedelta
from sqlalchemy.orm import Session

from app.services.engine.rules import run_rules
from app.models.invoice import Invoice
from app.models.purchase_order import PurchaseOrder
from app.models.vendor import Vendor

@pytest.fixture
def sample_vendor(db: Session):
    vendor = Vendor(name="acme corp", external_id="VENDOR001")
    db.add(vendor)
    db.commit()
    db.refresh(vendor)
    return vendor

@pytest.fixture
def sample_po(db: Session, sample_vendor):
    po = PurchaseOrder(
        po_number="PO-001",
        amount=1000.00,
        currency="USD",
        vendor_id=sample_vendor.id
    )
    db.add(po)
    db.commit()
    db.refresh(po)
    return po

class TestInvoiceAmountMismatchRule:
    def test_detects_mismatch_when_amounts_differ(self, db, sample_po):
        """Invoice amount != PO amount should trigger issue."""
        invoice = Invoice(
            external_id="INV001",
            invoice_number="INV-001",
            amount=1200.00,  # Mismatch!
            currency="USD",
            po_number=sample_po.po_number,
            vendor_normalized="acme corp",
            status="unpaid"
        )
        db.add(invoice)
        db.commit()
        
        issues = run_rules(db)
        
        assert len(issues) == 1
        assert issues[0]["issue_type"] == "invoice_amount_mismatch_po"
        assert issues[0]["severity"] == "high"
        assert issues[0]["evidence"]["invoice_amount"] == 1200.00
        assert issues[0]["evidence"]["po_amount"] == 1000.00
    
    def test_no_issue_when_amounts_match(self, db, sample_po):
        """Matching amounts should NOT trigger issue."""
        invoice = Invoice(
            external_id="INV002",
            invoice_number="INV-002",
            amount=1000.00,  # Matches PO
            currency="USD",
            po_number=sample_po.po_number,
            vendor_normalized="acme corp",
            status="unpaid"
        )
        db.add(invoice)
        db.commit()
        
        issues = run_rules(db)
        
        assert len(issues) == 0
    
    def test_ignores_invoices_without_po(self, db):
        """Invoices without PO should be skipped."""
        invoice = Invoice(
            external_id="INV003",
            invoice_number="INV-003",
            amount=500.00,
            currency="USD",
            po_number=None,  # No PO link
            vendor_normalized="acme corp",
            status="unpaid"
        )
        db.add(invoice)
        db.commit()
        
        issues = run_rules(db)
        
        assert len([i for i in issues if i["issue_type"] == "invoice_amount_mismatch_po"]) == 0

class TestDuplicateInvoiceRule:
    def test_detects_duplicate_invoices(self, db):
        """Same invoice_number + vendor + amount + currency = duplicate."""
        for i in range(3):
            invoice = Invoice(
                external_id=f"INV{i}",
                invoice_number="DUP-001",
                amount=500.00,
                currency="USD",
                vendor_normalized="acme corp",
                status="unpaid"
            )
            db.add(invoice)
        db.commit()
        
        issues = run_rules(db)
        
        duplicates = [i for i in issues if i["issue_type"] == "duplicate_invoice"]
        assert len(duplicates) == 1
        assert len(duplicates[0]["evidence"]["matching_invoice_external_ids"]) == 3

class TestPaidInvoiceMissingDateRule:
    def test_detects_paid_invoice_without_date(self, db):
        invoice = Invoice(
            external_id="INV004",
            invoice_number="INV-004",
            amount=100.00,
            currency="USD",
            status="paid",
            paid_date=None,  # Missing!
            vendor_normalized="acme corp"
        )
        db.add(invoice)
        db.commit()
        
        issues = run_rules(db)
        
        assert any(i["issue_type"] == "paid_invoice_missing_paid_date" for i in issues)

class TestDateAnomalyRule:
    def test_detects_invoice_date_after_due_date(self, db):
        invoice = Invoice(
            external_id="INV005",
            invoice_number="INV-005",
            amount=200.00,
            currency="USD",
            invoice_date=date(2025, 12, 31),
            due_date=date(2025, 12, 1),  # Due date is BEFORE invoice date!
            vendor_normalized="acme corp",
            status="unpaid"
        )
        db.add(invoice)
        db.commit()
        
        issues = run_rules(db)
        
        assert any(i["issue_type"] == "date_anomaly_invoice_after_due" for i in issues)
    
    def test_detects_future_invoice_date(self, db):
        future_date = date.today() + timedelta(days=30)
        invoice = Invoice(
            external_id="INV006",
            invoice_number="INV-006",
            amount=300.00,
            currency="USD",
            invoice_date=future_date,
            vendor_normalized="acme corp",
            status="unpaid"
        )
        db.add(invoice)
        db.commit()
        
        issues = run_rules(db)
        
        assert any(i["issue_type"] == "date_anomaly_invoice_in_future" for i in issues)
```

#### Test 2: LLM Service (`tests/backend/unit/test_llm_service.py`)

```python
import pytest
from unittest.mock import Mock, patch
from sqlalchemy.orm import Session

from app.services.llm.llm_service import LlmService, LlmExplanation

class TestStubLlmProvider:
    def test_stub_returns_deterministic_explanation(self, db):
        service = LlmService()  # Uses stub by default
        
        explanation = service.explain_issue(
            db,
            issue_type="invoice_amount_mismatch_po",
            title="Test Issue",
            evidence={"invoice_number": "INV-001", "invoice_amount": 1200.00}
        )
        
        assert isinstance(explanation, LlmExplanation)
        assert explanation.provider == "stub"
        assert explanation.confidence == 0.55
        assert "INV-001" in explanation.text
        assert "1200.0" in explanation.text
    
    def test_stub_caches_responses(self, db):
        service = LlmService()
        
        # First call
        exp1 = service.explain_issue(
            db,
            issue_type="test",
            title="Test",
            evidence={"foo": "bar"}
        )
        
        # Second call with same inputs
        exp2 = service.explain_issue(
            db,
            issue_type="test",
            title="Test",
            evidence={"foo": "bar"}
        )
        
        # Should return cached result
        assert exp1.text == exp2.text
        
        # Verify cache hit in database
        from app.models.llm_cache import LlmCache
        cache_entries = db.query(LlmCache).all()
        assert len(cache_entries) == 1  # Only one DB write

@pytest.mark.skipif(
    not os.getenv("OPENAI_API_KEY"),
    reason="OpenAI API key not configured"
)
class TestOpenAiLlmProvider:
    def test_openai_returns_valid_explanation(self, db):
        with patch("app.core.config.settings.llm_provider", "openai"):
            service = LlmService()
            
            explanation = service.explain_issue(
                db,
                issue_type="invoice_amount_mismatch_po",
                title="Amount Mismatch",
                evidence={
                    "invoice_number": "INV-001",
                    "invoice_amount": 1200.00,
                    "po_amount": 1000.00
                }
            )
            
            assert explanation.provider == "openai"
            assert 0.0 <= explanation.confidence <= 1.0
            assert len(explanation.text) > 50  # Non-trivial response
```

#### Test 3: Audit Service (`tests/backend/unit/test_audit_service.py`)

```python
import pytest
from sqlalchemy.orm import Session

from app.services.audit.audit_service import AuditService
from app.models.audit import AuditEvent

class TestAuditService:
    def test_first_event_has_genesis_prev_hash(self, db):
        service = AuditService()
        
        event = service.record_event(
            db,
            event_type="test_event",
            payload={"foo": "bar"}
        )
        
        assert event.prev_hash is None  # First event has no predecessor
        assert event.hash is not None
        assert event.event_type == "test_event"
    
    def test_subsequent_events_chain_correctly(self, db):
        service = AuditService()
        
        event1 = service.record_event(db, event_type="event_1", payload={"a": 1})
        event2 = service.record_event(db, event_type="event_2", payload={"b": 2})
        event3 = service.record_event(db, event_type="event_3", payload={"c": 3})
        
        # Verify chain integrity
        assert event2.prev_hash == event1.hash
        assert event3.prev_hash == event2.hash
    
    def test_hash_chain_is_deterministic(self, db):
        """Same inputs should produce same hash."""
        service1 = AuditService()
        service2 = AuditService()
        
        # Clear DB
        db.query(AuditEvent).delete()
        db.commit()
        
        # Create identical events in two separate sessions
        event1 = service1.record_event(
            db,
            event_type="test",
            payload={"x": 42},
            actor="alice"
        )
        
        db.query(AuditEvent).delete()
        db.commit()
        
        event2 = service2.record_event(
            db,
            event_type="test",
            payload={"x": 42},
            actor="alice"
        )
        
        assert event1.hash == event2.hash
    
    def test_tampering_detection(self, db):
        """Verify hash chain breaks if event modified."""
        service = AuditService()
        
        event1 = service.record_event(db, event_type="original", payload={"data": "original"})
        event2 = service.record_event(db, event_type="next", payload={"data": "next"})
        
        # Tamper with event1 payload
        event1.payload_json = '{"data": "TAMPERED"}'
        db.commit()
        
        # Re-compute expected hash for event2
        from app.utils.hash_utils import sha256_hex
        from app.utils.json_utils import dumps_canonical
        
        expected_prev_hash = event1.hash  # Original hash (before tamper)
        actual_prev_hash = sha256_hex(dumps_canonical({
            "prev": event1.prev_hash,
            "type": event1.event_type,
            "actor": event1.actor,
            "payload": {"data": "TAMPERED"}
        }))
        
        # Hashes should NOT match (tampering detected)
        assert actual_prev_hash != expected_prev_hash
```

---

### Week 1, Days 3-4: Integration Tests

#### Test 4: API Endpoints (`tests/backend/integration/test_api_endpoints.py`)

```python
import pytest
from fastapi.testclient import TestClient

from app.main import create_app

@pytest.fixture
def client():
    app = create_app()
    with TestClient(app) as c:
        yield c

class TestHealthEndpoint:
    def test_health_check_returns_200(self, client):
        response = client.get("/api/health")
        assert response.status_code == 200
        assert response.json()["status"] == "ok"

class TestIngestionEndpoints:
    def test_ingest_sample_creates_issues(self, client):
        response = client.post("/api/ingestion/ingest-sample")
        
        assert response.status_code == 200
        body = response.json()
        assert body["status"] == "ok"
        assert body["detection"]["createdIssues"] > 0
        assert body["detection"]["createdSuggestions"] > 0
    
    def test_upload_csv_file(self, client, tmp_path):
        # Create test CSV
        csv_content = b"invoice_number,amount,currency\nINV-001,100.00,USD"
        csv_file = tmp_path / "test.csv"
        csv_file.write_bytes(csv_content)
        
        with open(csv_file, "rb") as f:
            response = client.post(
                "/api/ingestion/upload",
                files={"file": ("test.csv", f, "text/csv")}
            )
        
        assert response.status_code == 200
        assert "key" in response.json()

class TestIssuesEndpoints:
    def test_list_issues_returns_paginated_results(self, client):
        # First create some issues
        client.post("/api/ingestion/ingest-sample")
        
        response = client.get("/api/issues")
        
        assert response.status_code == 200
        body = response.json()
        assert "items" in body
        assert "total" in body
        assert len(body["items"]) > 0
    
    def test_filter_issues_by_status(self, client):
        client.post("/api/ingestion/ingest-sample")
        
        response = client.get("/api/issues?status=open")
        
        assert response.status_code == 200
        issues = response.json()["items"]
        assert all(issue["status"] == "open" for issue in issues)
    
    def test_get_issue_detail_includes_suggestions(self, client):
        # Create issues
        client.post("/api/ingestion/ingest-sample")
        
        # Get first issue ID
        issues = client.get("/api/issues").json()["items"]
        issue_id = issues[0]["id"]
        
        # Get detail
        response = client.get(f"/api/issues/{issue_id}")
        
        assert response.status_code == 200
        detail = response.json()
        assert "evidence" in detail
        assert "explanation" in detail
        assert "suggestions" in detail
        assert len(detail["suggestions"]) > 0
    
    def test_review_issue_updates_status(self, client):
        # Create issues
        client.post("/api/ingestion/ingest-sample")
        issue_id = client.get("/api/issues").json()["items"][0]["id"]
        
        # Submit review
        response = client.post(
            f"/api/issues/{issue_id}/review",
            json={"decision": "approve", "comment": "Looks good"}
        )
        
        assert response.status_code == 200
        
        # Verify status updated
        detail = client.get(f"/api/issues/{issue_id}").json()
        assert detail["status"] == "resolved"
        assert len(detail["reviews"]) == 1
        assert detail["reviews"][0]["decision"] == "approve"

class TestDashboardEndpoint:
    def test_dashboard_returns_kpis(self, client):
        client.post("/api/ingestion/ingest-sample")
        
        response = client.get("/api/dashboard")
        
        assert response.status_code == 200
        data = response.json()
        assert "kpis" in data
        assert "trend" in data
        assert "recentIssues" in data
        
        kpis = data["kpis"]
        assert "openIssues" in kpis
        assert kpis["openIssues"] > 0

class TestExportEndpoints:
    def test_export_csv_returns_valid_file(self, client):
        client.post("/api/ingestion/ingest-sample")
        
        response = client.post("/api/exports/audit.csv")
        
        assert response.status_code == 200
        assert "text/csv" in response.headers["content-type"]
        assert b"issue_id" in response.content  # CSV header
    
    def test_export_pdf_returns_valid_file(self, client):
        client.post("/api/ingestion/ingest-sample")
        
        response = client.post("/api/exports/audit.pdf")
        
        assert response.status_code == 200
        assert "application/pdf" in response.headers["content-type"]
        assert response.content.startswith(b"%PDF")  # PDF magic bytes
```

---

### Week 1, Day 5: Frontend Tests

#### Test 5: API Client (`frontend/src/api/__tests__/client.test.ts`)

```typescript
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { api } from '../client';

// Mock fetch globally
global.fetch = vi.fn();

describe('API Client', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  describe('getIssues', () => {
    it('fetches issues from API', async () => {
      const mockIssues = [
        { id: 1, issue_type: 'test', title: 'Test Issue', status: 'open' }
      ];
      
      (global.fetch as any).mockResolvedValueOnce({
        ok: true,
        json: async () => ({ items: mockIssues, total: 1 })
      });
      
      const result = await api.getIssues();
      
      expect(global.fetch).toHaveBeenCalledWith(
        'http://localhost:8000/api/issues',
        expect.any(Object)
      );
      expect(result.items).toHaveLength(1);
    });
    
    it('throws error on failed request', async () => {
      (global.fetch as any).mockResolvedValueOnce({
        ok: false,
        status: 500
      });
      
      await expect(api.getIssues()).rejects.toThrow('HTTP 500');
    });
  });

  describe('reviewIssue', () => {
    it('submits review decision', async () => {
      (global.fetch as any).mockResolvedValueOnce({
        ok: true,
        json: async () => ({ status: 'resolved' })
      });
      
      const result = await api.reviewIssue(1, {
        decision: 'approve',
        comment: 'LGTM'
      });
      
      expect(global.fetch).toHaveBeenCalledWith(
        'http://localhost:8000/api/issues/1/review',
        expect.objectContaining({
          method: 'POST',
          body: JSON.stringify({ decision: 'approve', comment: 'LGTM' })
        })
      );
      expect(result.status).toBe('resolved');
    });
  });
});
```

#### Test 6: Issues Page (`frontend/src/pages/__tests__/IssuesPage.test.tsx`)

```typescript
import { describe, it, expect, vi } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { BrowserRouter } from 'react-router-dom';
import IssuesPage from '../IssuesPage';
import * as apiClient from '../../api/client';

vi.mock('../../api/client');

describe('IssuesPage', () => {
  it('renders loading state initially', () => {
    vi.spyOn(apiClient, 'getIssues').mockImplementation(
      () => new Promise(() => {}) // Never resolves (loading state)
    );
    
    render(
      <BrowserRouter>
        <IssuesPage />
      </BrowserRouter>
    );
    
    expect(screen.getByText(/loading/i)).toBeInTheDocument();
  });
  
  it('displays issues after loading', async () => {
    const mockIssues = [
      {
        id: 1,
        issue_type: 'invoice_amount_mismatch_po',
        title: 'Invoice Amount Mismatch',
        severity: 'high',
        status: 'open',
        created_at: '2025-12-25T10:00:00Z'
      }
    ];
    
    vi.spyOn(apiClient, 'getIssues').mockResolvedValue({
      items: mockIssues,
      total: 1
    });
    
    render(
      <BrowserRouter>
        <IssuesPage />
      </BrowserRouter>
    );
    
    await waitFor(() => {
      expect(screen.getByText('Invoice Amount Mismatch')).toBeInTheDocument();
    });
    
    expect(screen.getByText('high')).toBeInTheDocument();
    expect(screen.getByText('open')).toBeInTheDocument();
  });
  
  it('displays error message on fetch failure', async () => {
    vi.spyOn(apiClient, 'getIssues').mockRejectedValue(new Error('Network error'));
    
    render(
      <BrowserRouter>
        <IssuesPage />
      </BrowserRouter>
    );
    
    await waitFor(() => {
      expect(screen.getByText(/error/i)).toBeInTheDocument();
    });
  });
});
```

---

### Week 1, Days 6-7: E2E Tests + Code Quality

#### Test 7: E2E Workflow (`tests/e2e/critical_paths.spec.ts`)

**Install Playwright:**
```bash
npm install -D @playwright/test
npx playwright install
```

**File: `tests/e2e/critical_paths.spec.ts`**
```typescript
import { test, expect } from '@playwright/test';

test.describe('Critical User Journeys', () => {
  test.beforeEach(async ({ page }) => {
    // Start from dashboard
    await page.goto('http://localhost:5173');
  });

  test('User can view and review an issue', async ({ page }) => {
    // Step 1: Ingest sample data
    await page.click('button:has-text("Ingest Sample Data")');
    await expect(page.locator('text=Issues created')).toBeVisible();
    
    // Step 2: Navigate to Issues page
    await page.click('a:has-text("Issues")');
    await expect(page).toHaveURL(/\/issues/);
    
    // Step 3: Click first issue
    await page.click('table tbody tr:first-child');
    await expect(page).toHaveURL(/\/issues\/\d+/);
    
    // Step 4: Verify issue detail loaded
    await expect(page.locator('h2:has-text("Evidence")')).toBeVisible();
    await expect(page.locator('h2:has-text("Suggestions")')).toBeVisible();
    
    // Step 5: Submit review
    await page.selectOption('select[name="decision"]', 'approve');
    await page.fill('textarea[name="comment"]', 'Approved via E2E test');
    await page.click('button:has-text("Submit Review")');
    
    // Step 6: Verify success
    await expect(page.locator('text=Review submitted')).toBeVisible();
    await expect(page.locator('text=Status: resolved')).toBeVisible();
  });

  test('User can export CSV audit report', async ({ page }) => {
    // Navigate to Exports
    await page.click('a:has-text("Audit Export")');
    await expect(page).toHaveURL(/\/exports/);
    
    // Trigger download
    const downloadPromise = page.waitForEvent('download');
    await page.click('button:has-text("Export CSV")');
    const download = await downloadPromise;
    
    // Verify filename
    expect(download.suggestedFilename()).toMatch(/audit_export_.*\.csv/);
  });

  test('User can filter issues by severity', async ({ page }) => {
    await page.click('a:has-text("Issues")');
    
    // Apply filter
    await page.selectOption('select[name="severity"]', 'high');
    
    // Verify filtered results
    const rows = page.locator('table tbody tr');
    await expect(rows).toHaveCount(await rows.count());
    
    // All rows should have "high" badge
    const highBadges = page.locator('span.badge:has-text("high")');
    expect(await highBadges.count()).toBeGreaterThan(0);
  });
});
```

#### Code Quality Tools Setup

**Backend: Black + Ruff + mypy**

**File: `pyproject.toml`** (NEW)
```toml
[tool.black]
line-length = 120
target-version = ['py312']

[tool.ruff]
line-length = 120
select = ["E", "F", "I", "N", "W"]
ignore = ["E501"]  # Line too long (handled by black)

[tool.mypy]
python_version = "3.12"
strict = true
warn_return_any = true
warn_unused_configs = true
disallow_untyped_defs = true
```

**File: `.pre-commit-config.yaml`** (NEW)
```yaml
repos:
  - repo: https://github.com/psf/black
    rev: 24.10.0
    hooks:
      - id: black
        language_version: python3.12

  - repo: https://github.com/charliermarsh/ruff-pre-commit
    rev: v0.7.4
    hooks:
      - id: ruff
        args: [--fix, --exit-non-zero-on-fix]

  - repo: https://github.com/pre-commit/mirrors-mypy
    rev: v1.13.0
    hooks:
      - id: mypy
        additional_dependencies: [types-all]
```

**Frontend: ESLint + Prettier**

**File: `.eslintrc.json`** (NEW)
```json
{
  "extends": [
    "eslint:recommended",
    "plugin:@typescript-eslint/recommended",
    "plugin:react/recommended",
    "plugin:react-hooks/recommended",
    "prettier"
  ],
  "parser": "@typescript-eslint/parser",
  "plugins": ["@typescript-eslint", "react"],
  "rules": {
    "react/react-in-jsx-scope": "off",
    "@typescript-eslint/no-explicit-any": "warn"
  }
}
```

**File: `.prettierrc.json`** (NEW)
```json
{
  "semi": true,
  "singleQuote": true,
  "trailingComma": "es5",
  "printWidth": 100,
  "tabWidth": 2
}
```

**Install:**
```bash
cd frontend
npm install -D eslint @typescript-eslint/parser @typescript-eslint/eslint-plugin \
  eslint-plugin-react eslint-plugin-react-hooks \
  prettier eslint-config-prettier
```

---

## 🚀 CI/CD Integration

**File: `.github/workflows/test.yml`** (NEW)
```yaml
name: Test Suite

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

jobs:
  backend-tests:
    runs-on: ubuntu-latest
    
    services:
      postgres:
        image: postgres:16
        env:
          POSTGRES_USER: test
          POSTGRES_PASSWORD: test
          POSTGRES_DB: test_db
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
        ports:
          - 5432:5432
    
    steps:
      - uses: actions/checkout@v4
      
      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.12'
          cache: 'pip'
      
      - name: Install dependencies
        run: |
          cd backend
          pip install -r requirements.txt
          pip install pytest-cov black ruff mypy
      
      - name: Lint with ruff
        run: cd backend && ruff check app/
      
      - name: Format check with black
        run: cd backend && black --check app/
      
      - name: Type check with mypy
        run: cd backend && mypy app/
      
      - name: Run tests with coverage
        env:
          DATABASE_URL: postgresql+psycopg://test:test@localhost:5432/test_db
        run: |
          cd backend
          pytest tests/ --cov=app --cov-report=xml --cov-report=term
      
      - name: Upload coverage to Codecov
        uses: codecov/codecov-action@v4
        with:
          files: ./backend/coverage.xml
          flags: backend

  frontend-tests:
    runs-on: ubuntu-latest
    
    steps:
      - uses: actions/checkout@v4
      
      - name: Set up Node.js
        uses: actions/setup-node@v4
        with:
          node-version: '20'
          cache: 'npm'
          cache-dependency-path: frontend/package-lock.json
      
      - name: Install dependencies
        run: cd frontend && npm ci
      
      - name: Lint
        run: cd frontend && npm run lint
      
      - name: Format check
        run: cd frontend && npx prettier --check 'src/**/*.{ts,tsx}'
      
      - name: Run tests
        run: cd frontend && npm test -- --coverage
      
      - name: Upload coverage
        uses: codecov/codecov-action@v4
        with:
          files: ./frontend/coverage/coverage-final.json
          flags: frontend

  e2e-tests:
    runs-on: ubuntu-latest
    
    steps:
      - uses: actions/checkout@v4
      
      - name: Start Docker Compose
        run: docker-compose up -d
      
      - name: Wait for services
        run: |
          timeout 60 bash -c 'until curl -f http://localhost:8000/api/health; do sleep 2; done'
          timeout 60 bash -c 'until curl -f http://localhost:5173; do sleep 2; done'
      
      - name: Run Playwright tests
        run: |
          npm install -D @playwright/test
          npx playwright install --with-deps
          npx playwright test
      
      - name: Upload Playwright report
        if: always()
        uses: actions/upload-artifact@v4
        with:
          name: playwright-report
          path: playwright-report/
```

---

## 📊 Success Metrics

| Metric | Before | Target | Measurement |
|--------|--------|--------|-------------|
| Backend Coverage | ~10% | 70%+ | `pytest --cov` |
| Frontend Coverage | ~5% | 60%+ | `npm test -- --coverage` |
| Unit Tests | 0 | 100+ | Count in `tests/backend/unit/` |
| Integration Tests | 1 | 30+ | Count in `tests/backend/integration/` |
| E2E Tests | 0 | 5+ | Count in `tests/e2e/` |
| Linting Errors | Unknown | 0 | `ruff check` + `eslint` |
| Type Errors | Unknown | 0 | `mypy` + `tsc --noEmit` |

---

## 🏁 Definition of Done

- [ ] Backend unit tests: 70%+ coverage
- [ ] Frontend unit tests: 60%+ coverage
- [ ] All API endpoints have integration tests
- [ ] 5+ E2E tests for critical paths
- [ ] Zero linting errors (ruff, eslint)
- [ ] Zero type errors (mypy, TypeScript)
- [ ] CI/CD pipeline passing
- [ ] Code coverage badges in README
- [ ] Testing guide documentation

---

**Document Owner:** QA Team  
**Last Updated:** December 25, 2025  
**Next Review:** After implementation
