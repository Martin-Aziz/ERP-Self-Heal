# ERP-Self-Heal MVP - Technical Architecture

## System Overview

ERP-Self-Heal is a **read-only finance-ops assistant** that ingests ERP exports and supporting documents, detects inconsistencies using deterministic rules and optional LLM explanations, generates confidence-thresholded suggestions, supports human review workflows, and produces audit-ready exports with an immutable hash-chain trail.

## Core Principles

1. **Read-Only**: No writes back to source ERP systems
2. **Deterministic**: Rule-based detection with predictable outcomes
3. **Confidence-Thresholded**: Suggestions require human approval below threshold
4. **Audit-First**: Immutable hash-chain for all events
5. **Explainable**: Every issue has evidence + reasoning

## Technology Stack

### Backend
- **FastAPI 0.115.6**: ASGI web framework with async support
- **SQLAlchemy 2.0.36**: ORM with lazy engine initialization
- **PostgreSQL 16**: Production database with JSON support
- **psycopg 3.2.3**: PostgreSQL adapter (pure Python)
- **Pydantic 2.x**: Request/response validation
- **pytest 8.3.4**: Integration testing with TestClient

### Frontend
- **React 18.3.1**: UI library with TypeScript
- **Vite 6.x**: Build tool and dev server
- **TypeScript 5.6**: Type-safe JavaScript
- **TanStack Router**: File-based routing
- **Vitest 2.1.9**: Unit/component testing

### Infrastructure
- **Docker Compose**: Multi-container orchestration
- **MinIO (latest)**: S3-compatible object storage
- **boto3**: AWS SDK for Python (S3 client)
- **Tesseract OCR**: PDF text extraction fallback

### Document Processing
- **pdfplumber**: Native PDF text extraction
- **pytesseract**: OCR for scanned PDFs
- **openpyxl**: Excel parsing (.xlsx)
- **pandas**: Tabular data manipulation
- **reportlab**: PDF generation for exports

## Data Model

### Core Entities
```python
# Normalized ERP data
Invoice          # invoice_number, amount, currency, status, paid_date
PurchaseOrder    # po_number, amount, currency, vendor
Vendor           # name, external_id

# Issue tracking
Issue            # issue_type, severity, status, evidence, explanation, fingerprint
Suggestion       # suggested_action, payload, reasoning, confidence, eligible
ReviewDecision   # decision (approve/reject), comment, decided_by

# Document storage
Document         # file_path, mime_type, size, s3_key
EmailMessage     # subject, sender, recipients, body, attachments

# Audit & caching
AuditEvent       # event_type, payload, hash, prev_hash (SHA256 chain)
LlmCache         # cache_key, response, model, tokens
```

### Relationships
```
Issue 1:N Suggestion    # Each issue can have multiple suggestions
Issue 1:N ReviewDecision # Each issue can be reviewed multiple times
Issue N:1 Invoice       # Issue references one invoice (if applicable)
Issue N:1 PurchaseOrder # Issue references one PO (if applicable)
Invoice N:1 Vendor      # Invoice belongs to one vendor
Invoice 1:N Document    # Invoice can have multiple docs (approval, receipt)
```

### Fingerprinting (Idempotency)
```python
# Issues are deduplicated by fingerprint
fingerprint = hashlib.sha256(json.dumps({
    "issue_type": "invoice_amount_mismatch_po",
    "invoice_id": 123,
    "po_id": 456
}, sort_keys=True).encode()).hexdigest()

# Prevents duplicate issues on re-ingestion
```

## Ingestion Pipeline

### 1. Upload Handler
```
POST /api/ingestion/upload
├─▶ Accept multipart/form-data
├─▶ Validate file type (CSV, JSON, XML, Excel, PDF, EML)
├─▶ Store raw file in MinIO (uploads/<uuid>/filename)
└─▶ Dispatch to appropriate parser
```

### 2. Format-Specific Parsers
```python
CSVParser      # pandas.read_csv() → normalize to Invoice/PO
JSONParser     # json.loads() → validate schema → create entities
XMLParser      # ElementTree → extract fields → normalize
ExcelParser    # openpyxl → iterate sheets → detect headers
PDFParser      # pdfplumber (native) → pytesseract (OCR fallback)
EmailParser    # email.message_from_bytes() → extract attachments
```

### 3. Entity Resolution
```python
# Normalize vendor names
vendor_name = vendor_name.strip().lower()
vendor = db.query(Vendor).filter_by(name=vendor_name).first()
if not vendor:
    vendor = Vendor(name=vendor_name, external_id=external_id)
    db.add(vendor)

# Link invoices to POs
invoice.purchase_order_id = db.query(PurchaseOrder)\
    .filter_by(po_number=invoice.po_number).first()?.id
```

### 4. Document Storage
```python
S3DocStore:
  if S3_ENDPOINT_URL:
    # Production: use boto3 → MinIO/S3
    s3.put_object(Bucket=..., Key=..., Body=...)
  else:
    # Testing: use local filesystem
    Path(DOCSTORE_LOCAL_ROOT / key).write_bytes(content)
```

## Detection Engine

### Rule Execution
```python
# rules.py
def detect_all_issues(db: Session) -> list[dict]:
    issues = []
    issues.extend(detect_invoice_amount_mismatch(db))
    issues.extend(detect_duplicate_invoices(db))
    issues.extend(detect_currency_mismatch(db))
    issues.extend(detect_missing_approvals(db))
    issues.extend(detect_paid_invoice_missing_date(db))
    issues.extend(detect_unpaid_invoice_has_date(db))
    issues.extend(detect_date_anomalies(db))
    return issues
```

### Rule Structure
```python
def detect_invoice_amount_mismatch(db: Session) -> list[dict]:
    # Query invoices with linked POs
    invoices = db.query(Invoice).filter(Invoice.purchase_order_id.isnot(None)).all()
    
    issues = []
    for inv in invoices:
        if inv.purchase_order.amount != inv.amount:
            issues.append({
                "issue_type": "invoice_amount_mismatch_po",
                "severity": "high",
                "entity_type": "invoice",
                "entity_external_id": inv.external_id,
                "title": f"Invoice amount differs from PO ({inv.invoice_number})",
                "description": "Invoice amount does not match linked PO amount.",
                "evidence": {
                    "invoice_external_id": inv.external_id,
                    "invoice_number": inv.invoice_number,
                    "invoice_amount": float(inv.amount),
                    "po_number": inv.purchase_order.po_number,
                    "po_amount": float(inv.purchase_order.amount),
                    "currency": inv.currency
                },
                "fingerprint": hashlib.sha256(...)
            })
    return issues
```

### Deduplication
```python
# Issue creation with fingerprint check
existing = db.query(Issue).filter_by(fingerprint=fingerprint).first()
if not existing:
    issue = Issue(**issue_dict)
    db.add(issue)
    db.flush()  # Get issue.id for suggestions
```

## LLM Orchestration

### Provider Abstraction
```python
class LlmProvider(ABC):
    @abstractmethod
    def explain_issue(self, issue_type: str, evidence: dict) -> tuple[str, float]:
        pass

class StubLlmProvider(LlmProvider):
    # Deterministic fallback
    def explain_issue(self, issue_type, evidence):
        template = TEMPLATES[issue_type]
        explanation = template.format(**evidence)
        return explanation, 0.55  # Fixed confidence

class OpenAiLlmProvider(LlmProvider):
    # GPT-4 with caching
    def explain_issue(self, issue_type, evidence):
        # Check cache first
        cache_key = hash(issue_type + json.dumps(evidence))
        cached = db.query(LlmCache).filter_by(cache_key=cache_key).first()
        if cached:
            return cached.response, cached.confidence
        
        # Call OpenAI API
        response = openai.ChatCompletion.create(
            model="gpt-4",
            messages=[{
                "role": "system",
                "content": "You are a finance-ops expert..."
            }, {
                "role": "user",
                "content": f"Explain: {issue_type}\nEvidence: {evidence}"
            }]
        )
        
        # Cache response
        db.add(LlmCache(cache_key=cache_key, response=...))
        return response, confidence
```

### Settings-Based Selection
```python
# settings.py
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "stub")

def get_llm_service() -> LlmService:
    if LLM_PROVIDER == "openai":
        return LlmService(OpenAiLlmProvider())
    else:
        return LlmService(StubLlmProvider())
```

## Suggestion Engine

### Deterministic Mapping
```python
SUGGESTION_RULES = {
    "invoice_amount_mismatch_po": {
        "action": "investigate_amount_mismatch",
        "payload": lambda evidence: {
            "invoiceExternalId": evidence["invoice_external_id"],
            "poNumber": evidence["po_number"]
        },
        "reasoning": "Invoice differs from PO. Verify lines, credit memos; correct in ERP.",
        "confidence": 0.92
    },
    "missing_approval_document": {
        "action": "request_or_attach_approval",
        "payload": lambda evidence: {
            "invoiceExternalId": evidence["invoice_external_id"]
        },
        "reasoning": "No approval present. Request/locate approval; do not pay until approved.",
        "confidence": 0.95
    },
    # ... 5 more rules
}
```

### Confidence Thresholding
```python
def build_suggestions(issue: Issue, settings: Settings) -> list[SuggestionDraft]:
    rule = SUGGESTION_RULES.get(issue.issue_type)
    if not rule:
        return []
    
    suggestion = SuggestionDraft(
        suggested_action=rule["action"],
        suggested_payload=rule["payload"](issue.evidence),
        reasoning=rule["reasoning"],
        confidence=rule["confidence"],
        eligible_for_auto_suggest=rule["confidence"] >= settings.confidence_threshold
    )
    return [suggestion]

# Default threshold: 0.85
# Suggestions with confidence >= 0.85 → "Above Threshold" (green)
# Suggestions with confidence < 0.85 → "Manual Review" (yellow)
```

## Audit Trail

### Hash-Chain Implementation
```python
class AuditService:
    def record_event(self, event_type: str, payload: dict, db: Session):
        # Get previous hash
        prev_event = db.query(AuditEvent)\
            .order_by(AuditEvent.created_at.desc()).first()
        prev_hash = prev_event.hash if prev_event else "genesis"
        
        # Compute new hash
        payload_json = json.dumps(payload, sort_keys=True)
        hash_input = f"{prev_hash}:{event_type}:{payload_json}"
        new_hash = hashlib.sha256(hash_input.encode()).hexdigest()
        
        # Store event
        event = AuditEvent(
            event_type=event_type,
            payload=payload,
            hash=new_hash,
            prev_hash=prev_hash
        )
        db.add(event)
        db.commit()

# Events recorded:
# - issue_created
# - suggestion_generated
# - review_approved
# - review_rejected
# - export_csv_generated
# - export_pdf_generated
```

### Chain Verification
```sql
WITH chain AS (
  SELECT id, hash, prev_hash,
         LAG(hash) OVER (ORDER BY created_at) AS expected_prev_hash
  FROM audit_events
)
SELECT id,
       CASE WHEN prev_hash = expected_prev_hash THEN 'VALID' ELSE 'BROKEN' END
FROM chain WHERE id > 1;

-- All rows should return 'VALID'
-- Any 'BROKEN' indicates tampering
```

## Export Service

### CSV Generation
```python
def export_audit_csv(db: Session) -> tuple[bytes, str, str]:
    # Query all issues with joins
    issues = db.query(Issue)\
        .options(
            joinedload(Issue.suggestions),
            joinedload(Issue.reviews)
        ).all()
    
    # Build CSV in memory
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=[...])
    writer.writeheader()
    
    for issue in issues:
        writer.writerow({
            "issue_id": issue.id,
            "issue_type": issue.issue_type,
            "evidence_json": json.dumps(issue.evidence),
            "suggestions_json": json.dumps([...]),
            "review_decisions_json": json.dumps([...])
        })
    
    # Store in MinIO
    content = output.getvalue().encode()
    filename = f"audit_export_{datetime.utcnow():%Y%m%d_%H%M%S}.csv"
    key = docstore.put_bytes(content, filename)
    
    # Record audit event
    audit_service.record_event("export_csv_generated", {...}, db)
    
    return content, filename, key
```

### PDF Generation
```python
def export_audit_pdf(db: Session) -> tuple[bytes, str, str]:
    from reportlab.lib.pagesizes import letter
    from reportlab.platypus import SimpleDocTemplate, Table, Paragraph
    
    # Build PDF in memory
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    elements = []
    
    # Title
    elements.append(Paragraph("ERP-Self-Heal Audit Report", title_style))
    
    # Issue table
    data = [["ID", "Type", "Severity", "Status", "Title"]]
    for issue in issues:
        data.append([issue.id, issue.issue_type, issue.severity, ...])
    
    table = Table(data)
    elements.append(table)
    
    doc.build(elements)
    
    # Store in MinIO + record event
    content = buffer.getvalue()
    filename = f"audit_export_{datetime.utcnow():%Y%m%d_%H%M%S}.pdf"
    key = docstore.put_bytes(content, filename)
    audit_service.record_event("export_pdf_generated", {...}, db)
    
    return content, filename, key
```

## API Design

### REST Principles
- **Resource-Based**: `/api/issues`, `/api/exports`
- **HTTP Methods**: GET (read), POST (create/action)
- **Status Codes**: 200 (OK), 201 (Created), 400 (Bad Request), 500 (Server Error)
- **JSON Payloads**: All requests/responses use `application/json`

### Route Structure
```
/api/health              GET   Health check
/api/ingestion/upload    POST  Upload file (multipart/form-data)
/api/ingestion/ingest-sample POST Ingest sample data (demo)
/api/issues              GET   List all issues (with filters)
/api/issues/{id}         GET   Get issue detail
/api/issues/{id}/review  POST  Submit review decision
/api/dashboard           GET   KPIs + trend + recent issues
/api/exports/audit.csv   POST  Generate CSV export
/api/exports/audit.pdf   POST  Generate PDF export
/api/settings            GET   Get current settings
/api/settings            POST  Update settings
```

### Error Handling
```python
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"}
    )

# Pydantic validation errors → 422
# SQLAlchemy integrity errors → 400
# Not found → 404
```

## Frontend Architecture

### Component Hierarchy
```
App
├─▶ Sidebar (navigation)
├─▶ Router
    ├─▶ DashboardPage
    │   ├─▶ KpiCard (3x)
    │   ├─▶ TrendChart (monthly)
    │   └─▶ RecentIssuesTable
    ├─▶ IssuesPage
    │   ├─▶ FilterBar (severity, status, search)
    │   └─▶ IssuesTable (with row click → navigate)
    ├─▶ IssueDetailPage
    │   ├─▶ EvidenceSection (JSON display)
    │   ├─▶ ExplanationSection (with confidence badge)
    │   ├─▶ SuggestionsTable (with threshold badges)
    │   ├─▶ ReviewHistorySection
    │   └─▶ ReviewForm (approve/reject)
    ├─▶ AuditExportPage
    │   ├─▶ ExportButton (CSV)
    │   └─▶ ExportButton (PDF)
    └─▶ SettingsPage
        ├─▶ ConfidenceSlider
        ├─▶ LlmProviderSelect
        └─▶ SaveButton
```

### State Management
```typescript
// No Redux/Zustand - just React state + fetch
const [issues, setIssues] = useState<Issue[]>([])
const [loading, setLoading] = useState(false)

useEffect(() => {
  setLoading(true)
  api.getIssues().then(setIssues).finally(() => setLoading(false))
}, [])
```

### API Client
```typescript
// frontend/src/api/client.ts
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'

export const api = {
  async getIssues(): Promise<Issue[]> {
    const res = await fetch(`${API_BASE_URL}/api/issues`)
    if (!res.ok) throw new Error(`HTTP ${res.status}`)
    return res.json()
  },
  
  async reviewIssue(issueId: number, data: ReviewData): Promise<Review> {
    const res = await fetch(`${API_BASE_URL}/api/issues/${issueId}/review`, {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify(data)
    })
    if (!res.ok) throw new Error(`HTTP ${res.status}`)
    return res.json()
  },
  
  // ... other methods
}
```

## Testing Strategy

### Backend (pytest)
```python
# tests/backend/test_api_workflow.py
def test_end_to_end_workflow():
    with TestClient(app) as client:
        # 1. Health check
        res = client.get("/api/health")
        assert res.status_code == 200
        
        # 2. Ingest sample data
        res = client.post("/api/ingestion/ingest-sample")
        assert res.json()["detection"]["createdIssues"] == 12
        
        # 3. List issues
        res = client.get("/api/issues")
        issues = res.json()
        assert len(issues) == 12
        
        # 4. Get issue detail
        res = client.get(f"/api/issues/{issues[0]['id']}")
        issue = res.json()
        assert issue["explanation"]
        assert len(issue["suggestions"]) > 0
        
        # 5. Review issue
        res = client.post(f"/api/issues/{issue['id']}/review", json={...})
        assert res.status_code == 200
        
        # 6. Export CSV
        res = client.post("/api/exports/audit.csv")
        assert res.status_code == 200
        assert b"issue_id,issue_type" in res.content
```

### Frontend (Vitest)
```typescript
// frontend/src/App.test.tsx
import { render, screen } from '@testing-library/react'
import { describe, it, expect } from 'vitest'
import App from './App'

describe('App', () => {
  it('renders sidebar', () => {
    render(<App />)
    expect(screen.getByText('ERP-Self-Heal')).toBeInTheDocument()
    expect(screen.getByText('Dashboard')).toBeInTheDocument()
  })
})
```

### Test Configuration
```python
# tests/backend/conftest.py
os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")
os.environ.setdefault("S3_ENDPOINT_URL", "")  # Force local filesystem
os.environ.setdefault("DOCSTORE_LOCAL_ROOT", "/tmp/docstore")
os.environ.setdefault("LLM_PROVIDER", "stub")

# Ensures:
# - SQLite :memory: with StaticPool (single connection)
# - Local filesystem docstore (no MinIO dependency)
# - Stub LLM (no OpenAI API calls)
```

## Docker Compose

### Service Dependencies
```yaml
services:
  db:
    # PostgreSQL 16 with health check
    # Volume: pgdata:/var/lib/postgresql/data
  
  minio:
    # MinIO S3-compatible store
    # Volume: miniodata:/data
    # Ports: 9000 (API), 9001 (Console)
  
  api:
    # FastAPI backend
    # Depends on: db (healthy), minio (started)
    # Env: DATABASE_URL, S3_ENDPOINT_URL, S3_ACCESS_KEY_ID
  
  frontend:
    # React + Vite dev server
    # Depends on: api (started)
    # Env: VITE_API_BASE_URL=http://localhost:8000
```

### Build Process
```dockerfile
# backend/Dockerfile
FROM python:3.12-slim
RUN apt-get update && apt-get install -y tesseract-ocr
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

# frontend/Dockerfile
FROM node:20-alpine
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]
```

## Security Considerations

### Current (MVP)
- ❌ No authentication (local-user hardcoded)
- ❌ No authorization (all users see all data)
- ❌ No HTTPS (HTTP only)
- ✅ SQL injection protected (SQLAlchemy ORM)
- ✅ Input validation (Pydantic models)
- ✅ Secrets in .env (not committed)

### Production Recommendations
1. **Authentication**: OAuth2 + JWT tokens
2. **Authorization**: Role-based access control (RBAC)
3. **Encryption**: TLS/SSL for all traffic
4. **Secrets Management**: Vault, AWS Secrets Manager
5. **Rate Limiting**: Per-user API throttling
6. **Audit Logging**: All user actions logged
7. **Data Masking**: PII redaction in logs/exports

## Performance Optimization

### Database
- **Indexes**: `CREATE INDEX idx_issues_status ON issues(status);`
- **Connection Pooling**: SQLAlchemy pool_size=20, max_overflow=10
- **Query Optimization**: `joinedload()` for N+1 prevention

### API
- **Streaming**: Large exports use `StreamingResponse`
- **Caching**: LLM responses cached in database
- **Background Tasks**: Long-running ingestion → async task queue

### Frontend
- **Code Splitting**: Lazy-load routes with `React.lazy()`
- **Memoization**: `useMemo()` for expensive computations
- **Virtual Scrolling**: Large tables use react-window

## Monitoring & Observability

### Logging
```python
import logging
logger = logging.getLogger(__name__)

# Structured logging
logger.info("Issue detected", extra={
    "issue_type": "invoice_amount_mismatch_po",
    "invoice_id": 123,
    "severity": "high"
})
```

### Metrics (Future)
- Request latency (p50, p95, p99)
- Issue detection rate
- Suggestion acceptance rate
- Export download frequency

### Health Checks
```python
@router.get("/health")
def health_check(db: Session = Depends(get_db)):
    # Verify database connectivity
    db.execute(text("SELECT 1"))
    
    # Verify MinIO connectivity (if configured)
    if os.getenv("S3_ENDPOINT_URL"):
        s3.list_buckets()
    
    return {"status": "ok"}
```

## Deployment Checklist

- [x] Docker Compose configuration
- [x] Environment variables in .env
- [x] Database migrations (init_db)
- [x] Health check endpoints
- [x] Error handling + logging
- [x] Integration tests
- [x] Frontend smoke tests
- [x] Documentation (README, DEPLOYMENT, ARCHITECTURE)
- [ ] Production secrets rotation
- [ ] SSL/TLS certificates
- [ ] Backup strategy
- [ ] Monitoring setup
- [ ] Incident response plan
