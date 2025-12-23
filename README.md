# ERP-Self-Heal MVP

**Read-only finance-ops assistant** that ingests ERP exports, detects inconsistencies, generates confidence-thresholded suggestions, and produces audit-ready exports with immutable hash-chain trail.

## Quick Start

```bash
# Start all services
docker compose up -d

# Wait for services to be healthy (~10 seconds)
docker compose ps

# Ingest sample data (creates 12 issues)
curl -X POST http://localhost:8000/api/ingestion/ingest-sample

# Open UI
open http://localhost:5173
```

## Features

✅ **Multi-Format Ingestion**: CSV, JSON, XML, Excel, PDF (OCR), Email  
✅ **Deterministic Detection**: 7 rule-based inconsistency checks  
✅ **LLM Explanations**: Optional GPT-4 integration (stub mode default)  
✅ **Confidence Thresholding**: Suggestions require 85% confidence for auto-suggest  
✅ **Human Review Workflow**: Approve/reject with justification  
✅ **Immutable Audit Trail**: SHA256 hash-chain for tamper-proof history  
✅ **Export Services**: CSV + PDF audit reports with streaming  

## Tech Stack

- **Backend**: FastAPI 0.115.6 + SQLAlchemy 2.0.36 + PostgreSQL 16
- **Frontend**: React 18.3.1 + TypeScript + Vite 6.x
- **Storage**: MinIO (S3-compatible) + PostgreSQL volumes
- **Testing**: pytest 8.3.4 + Vitest 2.1.9

## Documentation

- **[DEPLOYMENT.md](./DEPLOYMENT.md)**: Full deployment guide with UI workflow verification
- **[ARCHITECTURE.md](./ARCHITECTURE.md)**: Technical architecture and design decisions

## Project Structure

```
ERP-Self-Heal/
├── backend/
│   ├── app/
│   │   ├── api/routes/        # REST endpoints
│   │   ├── db/                # Database session management
│   │   ├── models/            # SQLAlchemy ORM models (12 tables)
│   │   ├── services/          # Business logic
│   │   │   ├── ingestion/     # Multi-format parsers (CSV/JSON/XML/Excel/PDF/Email)
│   │   │   ├── engine/        # 7 deterministic detection rules
│   │   │   ├── suggestions/   # Confidence-thresholded action generator
│   │   │   ├── llm/           # LLM orchestration (stub + OpenAI with caching)
│   │   │   ├── exports/       # CSV/PDF generation with streaming
│   │   │   ├── docstore/      # S3 abstraction (MinIO + local filesystem fallback)
│   │   │   └── audit/         # SHA256 hash-chain implementation
│   │   └── main.py            # FastAPI app with lifespan context manager
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── pages/             # Dashboard, Issues, IssueDetail, AuditExport, Settings
│   │   ├── api/               # Typed API client
│   │   └── main.tsx
│   ├── package.json
│   └── Dockerfile
├── tests/
│   ├── backend/               # End-to-end pytest workflow (health→ingest→review→export)
│   └── frontend/              # Vitest component smoke tests
├── docker-compose.yml         # 4 services: db, minio, api, frontend
├── .env                       # Environment variables (not committed)
├── .gitignore                 # Comprehensive (venv, node_modules, __pycache__, .env, etc.)
├── DEPLOYMENT.md              # Full deployment guide
├── ARCHITECTURE.md            # Technical architecture
└── README.md                  # This file
```

## Detection Rules

1. **invoice_amount_mismatch_po**: Invoice amount ≠ PO amount
2. **duplicate_invoice**: Multiple invoices (same vendor + amount + date)
3. **currency_mismatch**: Invoice currency ≠ PO currency
4. **missing_approval_document**: No approval document attached
5. **paid_invoice_missing_paid_date**: Invoice marked paid but no paid_date
6. **unpaid_invoice_has_paid_date**: Invoice unpaid but has paid_date
7. **date_anomaly_invoice_after_due**: Invoice date after due date

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/health` | GET | Health check |
| `/api/ingestion/upload` | POST | Upload file (multipart/form-data) |
| `/api/ingestion/ingest-sample` | POST | Generate demo data + detect issues |
| `/api/issues` | GET | List all issues (with filters) |
| `/api/issues/{id}` | GET | Get issue detail (evidence + suggestions + reviews) |
| `/api/issues/{id}/review` | POST | Submit review decision (approve/reject) |
| `/api/dashboard` | GET | KPIs + monthly trend + recent issues |
| `/api/exports/audit.csv` | POST | Generate CSV audit report (streaming) |
| `/api/exports/audit.pdf` | POST | Generate PDF audit report (streaming) |
| `/api/settings` | GET/POST | Get/update settings (confidence threshold, LLM provider) |

## Service Endpoints

| Service | URL | Credentials |
|---------|-----|-------------|
| Frontend UI | http://localhost:5173 | - |
| Backend API | http://localhost:8000 | - |
| API Docs (Swagger) | http://localhost:8000/docs | - |
| MinIO Console | http://localhost:9001 | `minio` / `minio12345` |
| PostgreSQL | localhost:5432 | `erp` / `erp` |

## Development

### Backend Tests (pytest)
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
pytest tests/ -v
```

### Frontend Tests (Vitest)
```bash
cd frontend
npm install
npm test
```

### Local Development (without Docker)
```bash
# Terminal 1: Start PostgreSQL + MinIO
docker compose up db minio

# Terminal 2: Start backend
cd backend
source venv/bin/activate
export DATABASE_URL=postgresql+psycopg://erp:erp@localhost:5432/erp_self_heal
export S3_ENDPOINT_URL=http://localhost:9000
export S3_ACCESS_KEY_ID=minio
export S3_SECRET_ACCESS_KEY=minio12345
export S3_BUCKET=erp-self-heal
uvicorn app.main:app --reload

# Terminal 3: Start frontend
cd frontend
npm run dev
```

## Configuration

### Environment Variables (.env)
```bash
# Database
DATABASE_URL=postgresql+psycopg://erp:erp@db:5432/erp_self_heal

# S3 Storage (MinIO in Docker, or AWS S3 in production)
S3_ENDPOINT_URL=http://minio:9000  # Omit for AWS S3
S3_ACCESS_KEY_ID=minio
S3_SECRET_ACCESS_KEY=minio12345
S3_BUCKET=erp-self-heal

# OCR (for scanned PDFs)
OCR_ENGINE=tesseract

# LLM Provider
LLM_PROVIDER=stub  # Options: "stub" (deterministic), "openai" (GPT-4)
OPENAI_API_KEY=sk-...  # Required only if LLM_PROVIDER=openai

# Suggestions
CONFIDENCE_THRESHOLD=0.85  # Suggestions above this are "Above Threshold" (green badge)

# Frontend
VITE_API_BASE_URL=http://localhost:8000
```

## UI Workflow

### 1. Dashboard (http://localhost:5173)
- View KPIs: Open issues, hours saved, cost avoided
- Monthly trend chart (last 6 months)
- Recent issues table (last 10)
- Click **"Ingest Sample Data"** to generate demo issues

### 2. Issues Page
- Table with all detected issues
- Filter by: Severity (high/medium/low), Status (open/resolved/dismissed)
- Search by: Issue type, entity ID, title
- Click any row → navigate to Issue Detail

### 3. Issue Detail Page (http://localhost:5173/issues/{id})
- **Evidence**: JSON display of relevant data (amounts, dates, vendors)
- **Explanation**: Deterministic or LLM-generated reasoning
- **Confidence**: Score (0.55 for stub, higher for deterministic suggestions)
- **Suggestions Table**: 
  - Suggested Action (e.g., "investigate_amount_mismatch")
  - Reasoning (detailed next steps)
  - Confidence (0.85-0.95 for deterministic rules)
  - Threshold Status: "Above Threshold" (green) or "Manual Review" (yellow)
- **Review History**: Past approve/reject decisions with justifications
- **Review Form**: Approve or reject with justification

### 4. Audit Export Page
- Click **"Export CSV"** → downloads `audit_export_YYYYMMDD_HHMMSS.csv`
- Click **"Export PDF"** → downloads `audit_export_YYYYMMDD_HHMMSS.pdf`
- Both exports include: issues, evidence, suggestions, reviews

### 5. Settings Page
- **Confidence Threshold**: Slider (0.0 - 1.0, default 0.85)
- **LLM Provider**: Dropdown (stub, openai)
- **OpenAI API Key**: Text input (only shown if provider=openai)
- Click **"Save Settings"** → updates configuration

## Troubleshooting

### Frontend not loading
```bash
docker compose logs frontend
# Check for build errors or port conflicts
# Common fix: docker compose restart frontend
```

### API 500 errors
```bash
docker compose logs api --tail=50
# Common cause: Database not ready (wait 10s after start)
# Common fix: docker compose restart api
```

### No issues detected after ingestion
```bash
# Check database
docker compose exec db psql -U erp -d erp_self_heal -c "SELECT COUNT(*) FROM issues;"

# Check API logs for detection errors
docker compose logs api | grep -i "detection"
```

### MinIO connection failed
```bash
# Verify MinIO is running
docker compose ps minio

# Test from API container
docker compose exec api curl -I http://minio:9000
```

### Clear all data and restart
```bash
# Stop containers and delete volumes
docker compose down -v

# Start fresh
docker compose up -d
```

## Architecture Overview

```
┌─────────────────┐
│   React UI      │  Port 5173 (Vite dev server)
│   TypeScript    │  • Dashboard (KPIs, trend, recent issues)
└────────┬────────┘  • Issues list (filter, search, navigate)
         │           • Issue detail (evidence, suggestions, review)
         │           • Audit export (CSV, PDF downloads)
         ▼           • Settings (confidence, LLM config)
┌─────────────────┐
│  FastAPI API    │  Port 8000 (Uvicorn ASGI server)
└────────┬────────┘  • Ingestion pipeline (multi-format parsers)
         │           • Detection engine (7 deterministic rules)
         ├──────────▶• LLM orchestration (stub + OpenAI with cache)
         │           • Suggestion engine (confidence thresholding)
         ▼           • Review workflow (approve/reject)
┌─────────────────┐  • Audit service (hash-chain)
│  PostgreSQL 16  │  • Export service (CSV/PDF streaming)
└─────────────────┘
         │           Tables:
         │           • invoices, purchase_orders, vendors
         │           • issues, suggestions, review_decisions
         │           • documents, email_messages
         │           • audit_events (hash + prev_hash)
         │           • llm_cache
         │
┌─────────────────┐
│  MinIO S3       │  Port 9000 (API), 9001 (Console)
└─────────────────┘  Bucket: erp-self-heal
                     • uploads/<uuid>/invoice_*.pdf
                     • uploads/<uuid>/approval_request.eml
                     • uploads/<uuid>/audit_export_*.csv
                     • uploads/<uuid>/audit_export_*.pdf
```

## Hash-Chain Audit Trail

Every significant event is recorded in an **immutable append-only log** with SHA256 hash-chaining:

```python
# Event structure
{
  "id": 1,
  "event_type": "issue_created",
  "payload": {"issue_id": 123, "issue_type": "invoice_amount_mismatch_po"},
  "hash": "a1b2c3d4...",  # SHA256(prev_hash + event_type + payload)
  "prev_hash": "genesis",  # Hash of previous event (or "genesis" for first)
  "created_at": "2025-12-23T10:08:38Z"
}
```

**Verification**: Any tampering breaks the chain, detectable via SQL query (see [DEPLOYMENT.md](./DEPLOYMENT.md)).

## Production Deployment

### Security Enhancements
1. **Authentication**: Add OAuth2 + JWT (FastAPI Users, Auth0)
2. **Authorization**: Role-based access control (admin, reviewer, viewer)
3. **HTTPS**: Use nginx reverse proxy with Let's Encrypt
4. **Secrets**: Migrate to Vault, AWS Secrets Manager, or Azure Key Vault
5. **Rate Limiting**: Add per-user API throttling (slowapi, nginx)

### Scalability
1. **Database**: Enable connection pooling (pool_size=20, max_overflow=10)
2. **Storage**: Migrate to AWS S3, GCS, or Azure Blob Storage
3. **Caching**: Add Redis for LLM response cache
4. **Background Jobs**: Use Celery for async ingestion
5. **Load Balancing**: Add nginx or AWS ALB for horizontal scaling

### Monitoring
1. **Logging**: ELK stack (Elasticsearch, Logstash, Kibana)
2. **Metrics**: Prometheus + Grafana (request latency, error rates)
3. **Tracing**: OpenTelemetry or Jaeger
4. **Alerts**: PagerDuty or Opsgenie for critical failures

### Backup Strategy
1. **Database**: Daily PostgreSQL dumps to S3
2. **Documents**: S3 versioning + lifecycle policies
3. **Recovery**: Test restore procedures quarterly

## License

MIT License - see LICENSE file for details

## Support

- **Deployment Guide**: [DEPLOYMENT.md](./DEPLOYMENT.md) - Complete UI workflow verification
- **Architecture Docs**: [ARCHITECTURE.md](./ARCHITECTURE.md) - Technical deep dive
- **API Documentation**: http://localhost:8000/docs - Interactive Swagger UI
- **MinIO Console**: http://localhost:9001 - Document storage browser
- **Database Queries**: See [DEPLOYMENT.md](./DEPLOYMENT.md#database-access) for sample SQL
