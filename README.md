# ERP-Self-Heal MVP

[![CI/CD Pipeline](https://github.com/your-org/erp-self-heal/actions/workflows/ci.yml/badge.svg)](https://github.com/your-org/erp-self-heal/actions)
[![Code Coverage](https://codecov.io/gh/your-org/erp-self-heal/branch/main/graph/badge.svg)](https://codecov.io/gh/your-org/erp-self-heal)
[![Security](https://img.shields.io/badge/security-Auth0%20%2B%20JWT-green.svg)](./docs/AUTH_SETUP.md)
[![Tests](https://img.shields.io/badge/tests-80%2B%20passing-brightgreen.svg)](./docs/TESTING_GUIDE.md)

**🔐 SECURE** read-only finance-ops assistant that ingests ERP exports, detects inconsistencies, generates confidence-thresholded suggestions, and produces audit-ready exports with immutable hash-chain trail.

## ⚡ Quick Start

```bash
# 1. Configure Auth0 (see AUTH_SETUP.md for details)
cp .env.example .env
# Edit .env with Auth0 credentials OR set EMERGENCY_AUTH_BYPASS=true for dev

# 2. Start all services
docker compose up -d

# 3. Wait for services to be healthy (~10 seconds)
docker compose ps

# 4. Apply database migrations
docker compose exec backend alembic upgrade head

# 5. Ingest sample data (requires admin role)
curl -X POST http://localhost:8000/api/ingestion/ingest-sample \
  -H "Authorization: Bearer <your-jwt-token>"

# 6. Open UI
open http://localhost:5173
```

## 🔒 Security Features (Phase 2 ✅)

✅ **OAuth2 + JWT Authentication** (Auth0)  
✅ **Role-Based Access Control** (admin, reviewer, viewer)  
✅ **User-Attributed Audit Trail** (every action tracked)  
✅ **Rate Limiting** (100/min general, 10/min uploads)  
✅ **HTTPS/TLS** with nginx reverse proxy  
✅ **Security Headers** (HSTS, CSP, X-Frame-Options)  

**See:** [AUTH_SETUP.md](./docs/AUTH_SETUP.md) for Auth0 configuration  
**See:** [PHASE2_IMPLEMENTATION_COMPLETE.md](./docs/PHASE2_IMPLEMENTATION_COMPLETE.md) for full security details

## 🧪 Testing & Quality (Phase 3 ✅)

✅ **70%+ Code Coverage** (enforced in CI)  
✅ **Automated Testing** (unit, integration, E2E, performance)  
✅ **CI/CD Pipeline** (GitHub Actions with 6 quality gates)  
✅ **Security Scanning** (safety, bandit, npm audit)  
✅ **Pre-commit Hooks** (black, flake8, isort, mypy)  

**See:** [TESTING_GUIDE.md](./docs/TESTING_GUIDE.md) for running tests  
**See:** [PHASE3_IMPLEMENTATION_COMPLETE.md](./docs/PHASE3_IMPLEMENTATION_COMPLETE.md) for test suite details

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
- **Security**: Auth0 (OAuth2 + JWT) + python-jose + slowapi (rate limiting)
- **Infrastructure**: Docker Compose + nginx (HTTPS/TLS termination)

## Documentation

- **[TESTING_GUIDE.md](./docs/TESTING_GUIDE.md)**: 🧪 Complete testing guide (running, writing, debugging)
- **[AUTH_SETUP.md](./docs/AUTH_SETUP.md)**: 🔐 Auth0 configuration and security setup
- **[PHASE2_IMPLEMENTATION_COMPLETE.md](./docs/PHASE2_IMPLEMENTATION_COMPLETE.md)**: Complete security implementation details
- **[PHASE3_IMPLEMENTATION_COMPLETE.md](./docs/PHASE3_IMPLEMENTATION_COMPLETE.md)**: Complete testing infrastructure details
- **[DEPLOYMENT.md](./docs/DEPLOYMENT.md)**: Full deployment guide with UI workflow verification
- **[ARCHITECTURE.md](./docs/ARCHITECTURE.md)**: Technical architecture and design decisions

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
**Authentication Required:** All endpoints except `/api/health` require valid JWT token in `Authorization: Bearer <token>` header.

| Endpoint | Method | Auth | RBAC | Description |
|----------|--------|------|------|-------------|
| `/api/health` | GET | ❌ | None | Health check |
| `/api/ingestion/upload` | POST | ✅ | Any | Upload file (rate limited: 10/min) |
| `/api/ingestion/ingest-sample` | POST | ✅ | **admin** | Generate demo data + detect issues |
| `/api/issues` | GET | ✅ | Any | List all issues (with filters) |
| `/api/issues/{id}` | GET | ✅ | Any | Get issue detail |
| `/api/issues/{id}/review` | POST | ✅ | **admin, reviewer** | Submit review decision |
| `/api/dashboard` | GET | ✅ | Any | KPIs + monthly trend |
| `/api/exports/audit.csv` | POST | ✅ | **admin, reviewer** | Generate CSV audit report |
| `/api/exports/audit.pdf` | POST | ✅ | **admin, reviewer** | Generate PDF audit report |
| `/api/settings` | GET | ✅ | Any | Get settings |

**Roles:**
- **admin**: Full access (review, export, ingest sample data)
- **reviewer**: Review issues, export reports
- **viewer**: Read-only access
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

### Running Tests

**Backend Tests (pytest):**
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt

# Run all tests with coverage
pytest tests/ -v --cov=app --cov-report=html --cov-report=term-missing

# Run specific test categories
pytest tests/ -m "unit"           # Unit tests only
pytest tests/ -m "integration"    # Integration tests
pytest tests/ -m "e2e"            # E2E workflows
pytest tests/ -m "performance"    # Performance tests

# Run tests in parallel (faster)
pytest tests/ -n auto

# View coverage report
open htmlcov/index.html  # macOS
xdg-open htmlcov/index.html  # Linux
```

**Frontend Tests (Vitest):**
```bash
cd frontend
npm install

# Run all tests with coverage
npm test -- --coverage

# Run in watch mode (development)
npm test -- --watch

# View coverage report
open coverage/lcov-report/index.html
```

**Pre-commit Hooks (optional but recommended):**
```bash
# Install pre-commit
pip install pre-commit
pre-commit install

# Run manually on all files
pre-commit run --all-files
```

**See [TESTING_GUIDE.md](./docs/TESTING_GUIDE.md) for comprehensive testing documentation.**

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
Auth0 Configuration (REQUIRED)
AUTH0_DOMAIN=your-tenant.auth0.com
AUTH0_CLIENT_ID=your-backend-client-id
AUTH0_AUDIENCE=https://erp-self-heal-api

# DEVELOPMENT ONLY - Bypass authentication (creates mock admin user)
# WARNING: Set to false in production!
EMERGENCY_AUTH_BYPASS=true

# CORS
CORS_ALLOW_ORIGINS=http://localhost:3000,http://localhost:5173

# OCR (for scanned PDFs)
OCR_ENGINE=tesseract

# LLM Provider
LLM_PROVIDER=stub  # Options: "stub" (deterministic), "openai" (GPT-4)
OPENAI_API_KEY=sk-...  # Required only if LLM_PROVIDER=openai

# Suggestions
CONFIDENCE_THRESHOLD=0.85  # Suggestions above this are "Above Threshold" (green badge)
```

### Frontend Environment Variables (frontend/.env)
```bash
# API Configuration
VITE_API_BASE_URL=http://localhost:8000

# Auth0 Configuration (REQUIRED)
VITE_AUTH0_DOMAIN=your-tenant.auth0.com
VITE_AUTH0_CLIENT_ID=your-frontend-client-id
VITE_AUTH0_AUDIENCE=https://erp-self-heal-api
```

**See [AUTH_SETUP.md](./AUTH_SETUP.md) for complete Auth0 configuration guide.**NAI_API_KEY=sk-...  # Required only if LLM_PROVIDER=openai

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
┌───⚠️ Security Checklist (CRITICAL)
- [ ] Set `EMERGENCY_AUTH_BYPASS=false` (NEVER true in production!)
- [ ] Configure Auth0 with production URLs
- [ ] Enable HTTPS with valid SSL certificates (Let's Encrypt)
- [ ] Restrict `CORS_ALLOW_ORIGINS` to production domain only
- [ ] Use AWS Secrets Manager or similar for sensitive values
- [ ] Apply database migrations: `alembic upgrade head`
- [ ] Assign roles to users in Auth0 dashboard
- [ ] Test authentication and authorization flows
- [ ] Enable rate limiting in nginx
- [ ] Set up monitoring and alerting

### Security Enhancements (Already Implemented)
✅ **Authentication**: OAuth2 + JWT (Auth0)  
✅ **Authorization**: Role-based access control (RBAC)  
✅ **HTTPS**: nginx reverse proxy with TLS termination  
✅ **Rate Limiting**: slowapi + nginx (100/min, 10/min uploads)  
✅ **Security Headers**: HSTS, CSP, X-Frame-Options  
✅ **Audit Logging**: User-attributed immutable trail  

### Additional Production Recommendations
1. **Secrets Management**: Migrate to AWS Secrets Manager, Azure Key Vault, or Vault
2. **IP Allowlisting**: Restrict admin endpoints to corporate network
3. **Advanced Monitoring**: Prometheus + Grafana for metrics
4. **Structured Logging**: JSON logs with correlation IDs
5. **Backup Strategy**: Automated PostgreSQL dumps + S3 versioning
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
