# ERP-Self-Heal MVP - Deployment Guide

## Quick Start

```bash
# Start all services
docker compose up -d

# Wait for services to be healthy (~10 seconds)
docker compose ps

# Ingest sample data
curl -X POST http://localhost:8000/api/ingestion/ingest-sample

# Open the UI
open http://localhost:5173
```

## Service Endpoints

| Service | URL | Credentials |
|---------|-----|-------------|
| Frontend UI | http://localhost:5173 | - |
| Backend API | http://localhost:8000 | - |
| API Docs | http://localhost:8000/docs | - |
| MinIO Console | http://localhost:9001 | `minio` / `minio12345` |
| PostgreSQL | localhost:5432 | `erp` / `erp` |

## Complete UI Workflow Verification

### 1. Dashboard Page
- **URL**: http://localhost:5173
- **Verify**:
  - KPIs show: 12 open issues, 14.5 hours saved, $1,087.50 cost avoided
  - Monthly trend chart displays December 2025 with 12 issues
  - Recent issues list shows 10 most recent issues
  - Click **"Ingest Sample Data"** button → should see success toast
  - Refresh to see updated KPIs

### 2. Issues Page
- **Navigation**: Click "Issues" in sidebar
- **Verify**:
  - Table shows 12 issues with columns: ID, Type, Severity, Status, Entity, Title
  - Severity badges: red (high), yellow (medium)
  - Status badges: blue (open), green (resolved)
  - Filters work: Severity dropdown, Status dropdown, Search box
  - Click any issue row → navigates to detail page

### 3. Issue Detail Page
- **URL**: http://localhost:5173/issues/1
- **Verify Evidence Section**:
  - Shows JSON evidence (invoice_external_id, invoice_number, amounts, etc.)
  - Well-formatted and readable
  
- **Verify Explanation Section**:
  - Shows deterministic rule explanation
  - Confidence score displayed: 0.55 (55%)
  - "Manual Review" badge (below 0.85 threshold)

- **Verify Suggestions Section**:
  - Table shows suggested actions
  - Confidence column: 0.92 (92%)
  - Threshold Status: "Above Threshold" (green badge)
  - Action: `investigate_amount_mismatch`
  - Reasoning: Clear description of next steps

- **Verify Review History Section**:
  - Shows review for issue #1 (if you approved it earlier)
  - Decision: "approve" with green badge
  - Decided by: "local-user"
  - Timestamp displayed
  - Justification shown

- **Test Review Form**:
  - Select "Approve" or "Reject"
  - Select a suggested action from dropdown
  - Enter justification text
  - Click "Submit Review" → should see success toast
  - Review appears in history immediately

### 4. Audit Export Page
- **Navigation**: Click "Audit Export" in sidebar
- **Verify CSV Export**:
  - Click **"Export CSV"** button
  - File downloads: `audit_export_YYYYMMDD_HHMMSS.csv`
  - Open in spreadsheet: shows all issues with full details
  - Columns: issue_id, issue_type, severity, status, evidence, suggestions, reviews

- **Verify PDF Export**:
  - Click **"Export PDF"** button
  - File downloads: `audit_export_YYYYMMDD_HHMMSS.pdf`
  - Open in PDF viewer: formatted audit report with title, timestamp, issue table

### 5. Settings Page
- **Navigation**: Click "Settings" in sidebar
- **Verify**:
  - Confidence Threshold slider: default 0.85 (85%)
  - LLM Provider: "stub" (deterministic fallback)
  - OpenAI API Key field (empty in stub mode)
  - Click **"Save Settings"** → should see success toast

## API Testing

### Health Check
```bash
curl http://localhost:8000/api/health
# Expected: {"status":"ok"}
```

### Ingest Sample Data
```bash
curl -X POST http://localhost:8000/api/ingestion/ingest-sample
# Expected: {"status":"ok","generated":{...},"detection":{...}}
```

### List Issues
```bash
curl http://localhost:8000/api/issues | python3 -m json.tool
# Expected: Array of 12 issues with full details
```

### Get Issue Detail
```bash
curl http://localhost:8000/api/issues/1 | python3 -m json.tool
# Expected: Issue with evidence, explanation, suggestions, reviews
```

### Review Issue
```bash
curl -X POST http://localhost:8000/api/issues/1/review \
  -H "Content-Type: application/json" \
  -d '{
    "decision": "approve",
    "suggestedAction": "investigate_amount_mismatch",
    "justification": "Verified with vendor; PO was amended."
  }'
# Expected: {"id":1,"issueId":1,"decision":"approve",...}
```

### Export CSV
```bash
curl -X POST http://localhost:8000/api/exports/audit.csv -o audit.csv
# Downloads CSV with all issues
```

### Export PDF
```bash
curl -X POST http://localhost:8000/api/exports/audit.pdf -o audit.pdf
# Downloads PDF audit report
```

### Dashboard KPIs
```bash
curl http://localhost:8000/api/dashboard | python3 -m json.tool
# Expected: {"kpis":{...},"trend":[...],"recentIssues":[...]}
```

## MinIO Document Store

### Access Console
1. Open http://localhost:9001
2. Login: `minio` / `minio12345`
3. Navigate to `erp-self-heal` bucket
4. Verify uploaded documents:
   - `uploads/*/invoice_INV-*.pdf` (sample PDF invoices)
   - `uploads/*/approval_request.eml` (sample email files)
   - `uploads/*/audit_export_*.csv` (exported CSV files)
   - `uploads/*/audit_export_*.pdf` (exported PDF files)

### List Objects via CLI
```bash
docker compose exec api python3 -c "
import boto3
s3 = boto3.client('s3', 
    endpoint_url='http://minio:9000',
    aws_access_key_id='minio',
    aws_secret_access_key='minio12345')
resp = s3.list_objects_v2(Bucket='erp-self-heal')
if 'Contents' in resp:
    for obj in resp['Contents']:
        print(f\"{obj['Key']} ({obj['Size']} bytes)\")
"
```

## Database Access

### Connect to PostgreSQL
```bash
docker compose exec db psql -U erp -d erp_self_heal
```

### Sample Queries
```sql
-- Count issues by type
SELECT issue_type, COUNT(*) FROM issues GROUP BY issue_type ORDER BY COUNT(*) DESC;

-- View recent issues
SELECT id, issue_type, severity, status, title FROM issues ORDER BY created_at DESC LIMIT 10;

-- View suggestions with high confidence
SELECT i.id, i.issue_type, s.suggested_action, s.confidence 
FROM issues i 
JOIN suggestions s ON s.issue_id = i.id 
WHERE s.confidence >= 0.85;

-- View audit trail
SELECT id, event_type, hash, prev_hash, created_at FROM audit_events ORDER BY created_at;

-- Verify hash chain integrity
WITH chain AS (
  SELECT id, event_type, hash, prev_hash, 
         LAG(hash) OVER (ORDER BY created_at) AS expected_prev_hash
  FROM audit_events
)
SELECT id, event_type, 
       CASE WHEN prev_hash = expected_prev_hash THEN 'VALID' ELSE 'BROKEN' END AS chain_status
FROM chain WHERE id > 1;
```

## Logs and Debugging

### View Service Logs
```bash
# All services
docker compose logs -f

# Specific service
docker compose logs -f api
docker compose logs -f frontend
docker compose logs -f db
docker compose logs -f minio

# Last 50 lines
docker compose logs --tail=50 api
```

### Check Service Status
```bash
docker compose ps
# All services should show "Up" or "Up (healthy)"
```

### Restart Services
```bash
# Restart specific service
docker compose restart api

# Rebuild and restart
docker compose up -d --build api
```

## Data Persistence

### Volumes
- `pgdata`: PostgreSQL database files
- `miniodata`: MinIO S3 storage

### Clear All Data
```bash
# Stop and remove containers + volumes
docker compose down -v

# Start fresh
docker compose up -d
```

## Architecture

```
┌─────────────────┐
│   React UI      │  Port 5173 (Vite dev server)
│   TypeScript    │  • Dashboard (KPIs, trend, recent issues)
│   Calm Blue UI  │  • Issues list (filter, search)
└────────┬────────┘  • Issue detail (evidence, suggestions, review)
         │           • Audit export (CSV, PDF)
         │           • Settings (confidence threshold, LLM)
         ▼
┌─────────────────┐
│  FastAPI API    │  Port 8000 (Uvicorn)
│  Python 3.12    │  • /api/health
└────────┬────────┘  • /api/ingestion/* (upload, sample)
         │           • /api/issues/* (list, detail, review)
         │           • /api/dashboard
         ├──────────▶• /api/exports/* (CSV, PDF)
         │           • /api/settings
         ▼
┌─────────────────┐
│  PostgreSQL 16  │  Port 5432
│  Database       │  • invoices, purchase_orders, vendors
└─────────────────┘  • issues, suggestions, review_decisions
         │           • documents, email_messages
         │           • audit_events (hash-chain)
         │           • llm_cache
         │
┌─────────────────┐
│  MinIO S3       │  Port 9000 (API), 9001 (Console)
│  Object Store   │  Bucket: erp-self-heal
└─────────────────┘  • uploads/* (PDFs, emails, exports)
```

## Detection Rules

1. **invoice_amount_mismatch_po**: Invoice amount differs from PO
2. **duplicate_invoice**: Multiple invoices with same vendor + amount
3. **currency_mismatch**: Invoice and PO have different currencies
4. **missing_approval_document**: No approval document attached
5. **paid_invoice_missing_paid_date**: Invoice marked paid but no date
6. **unpaid_invoice_has_paid_date**: Invoice unpaid but has paid date
7. **date_anomaly_invoice_after_due**: Invoice date after due date

## Confidence Thresholding

- **Default Threshold**: 0.85 (85%)
- **Above Threshold**: Suggestion eligible for auto-suggest (green badge)
- **Below Threshold**: Requires manual review (yellow badge)
- **Explanation Confidence**: 0.55 (stub mode, deterministic fallback)
- **Suggestion Confidence**: 0.85-0.95 (deterministic, rule-based)

## LLM Integration

### Stub Mode (Default)
- Deterministic explanations for all rules
- No external API calls
- Always returns confidence 0.55
- Cached in `llm_cache` table

### OpenAI Mode
1. Update `.env`: `LLM_PROVIDER=openai`
2. Set `OPENAI_API_KEY=sk-...`
3. Restart API: `docker compose restart api`
4. Explanations will use GPT-4 with caching

## Troubleshooting

### Frontend Not Loading
```bash
# Check container logs
docker compose logs frontend

# Rebuild
docker compose up -d --build frontend
```

### API 500 Errors
```bash
# Check logs
docker compose logs api --tail=100

# Common issues:
# - Database not ready: wait 10s after `docker compose up`
# - MinIO not accessible: check `docker compose ps`
```

### No Issues After Ingestion
```bash
# Check API logs
docker compose logs api | grep "Detection"

# Verify database
docker compose exec db psql -U erp -d erp_self_heal -c "SELECT COUNT(*) FROM issues;"
```

### MinIO Connection Failed
```bash
# Check MinIO is running
docker compose ps minio

# Verify from API container
docker compose exec api curl -I http://minio:9000
```

## Next Steps

### Production Deployment
1. Update `.env` with production secrets
2. Change `LLM_PROVIDER=openai` and set API key
3. Configure PostgreSQL with persistent volume backups
4. Use production-grade S3 (AWS S3, GCS, Azure Blob)
5. Add authentication (OAuth2, JWT)
6. Enable HTTPS (nginx reverse proxy)
7. Set up monitoring (Prometheus, Grafana)
8. Configure log aggregation (ELK stack)

### Feature Enhancements
1. Add more detection rules (ML-based anomaly detection)
2. Implement auto-resolution for high-confidence suggestions
3. Add notification system (email, Slack)
4. Build reconciliation workflow
5. Add role-based access control
6. Create mobile-responsive UI
7. Add batch ingestion (scheduled jobs)
8. Implement advanced analytics dashboard

## Support

- **Logs**: `docker compose logs -f api`
- **Database**: `docker compose exec db psql -U erp -d erp_self_heal`
- **API Docs**: http://localhost:8000/docs
- **MinIO Console**: http://localhost:9001
