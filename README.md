# ERP-Self-Heal MVP (Read-Only)

Finance-ops focused “self-healing” assistant that:
- Ingests ERP exports + supporting docs (CSV/XML/JSON/Excel/PDF/Email)
- Detects inconsistencies (deterministic rules)
- Produces clear explanations (optional LLM; deterministic fallback)
- Generates deterministic, thresholded suggestions (no ERP writes)
- Supports human review (approve/reject/comment)
- Produces audit-ready exports (PDF/CSV) with an immutable hash-chained audit trail

## Architecture (High-Level)
- **Frontend**: React + TypeScript (Vite) — calm, ERP-friendly screens
- **Backend**: FastAPI — ingestion, detection, suggestions, review, exports
- **Database**: PostgreSQL — normalized entities + issues + audit log
- **Document store**: MinIO (S3-compatible) — PDFs/emails/exports
- **OCR**: Tesseract (inside API container)

Key constraint: **MVP is read-only to ERP** (we ingest exports only; suggestions are for humans to apply).

## Data Model (MVP)
Normalized tables (Postgres):
- `invoices`, `purchase_orders`, `vendors`
- `documents` (S3 key + extracted text)
- `issues` (evidence JSON + explanation)
- `suggestions` (deterministic action + payload + confidence)
- `review_decisions` (human approve/reject/comment)
- `audit_events` (append-only hash chain)

## API (MVP)
- `GET /api/health`
- `POST /api/ingestion/upload` (file upload)
- `POST /api/ingestion/ingest-sample` (generates sample data + PDF + email, then runs detection)
- `GET /api/issues`
- `GET /api/issues/{id}`
- `POST /api/issues/{id}/review`
- `GET /api/dashboard`
- `POST /api/exports/audit.csv` (streams CSV)
- `POST /api/exports/audit.pdf` (streams PDF)
- `GET /api/settings`

See docs:
- [docs/architecture.md](docs/architecture.md)
- [docs/api.md](docs/api.md)

## Inconsistency Engine
Two-layer approach:
1) **Deterministic rules** (creates Issues + evidence)
	 - Invoice amount ≠ PO amount
	 - Paid/unpaid mismatches
	 - Duplicates
	 - Currency mismatches
	 - Date anomalies
	 - Missing approval docs
2) **LLM reasoning** (optional): only for explanations; suggestions remain deterministic.

## Confidence Threshold Behavior
- Each suggestion has a `confidence`.
- If `confidence >= CONFIDENCE_THRESHOLD` it’s marked `eligibleForAutoSuggest=true`.
- Below threshold: still shown, but explicitly **manual-review only**.

## Run Locally (Docker)
Prereqs: Docker Desktop

1) Create env file (already included for convenience)
- `.env` exists with safe local defaults
- Optionally copy `.env.example` → `.env` and edit

2) Start stack
- `docker compose up --build`

3) Open apps
- Frontend: `http://localhost:5173`
- Backend: `http://localhost:8000/docs`
- MinIO console: `http://localhost:9001` (user `minio`, pass `minio12345`)

4) Generate demo dataset
- In the UI: Dashboard → **Ingest Sample Data**
- Or via curl:
	- `curl -X POST http://localhost:8000/api/ingestion/ingest-sample`

5) Review + export
- Go to Issues → open any issue → Approve/Reject
- Go to Audit Export → Export CSV/PDF

## LLM (Optional)
Default is deterministic stub (`LLM_PROVIDER=stub`).

To enable OpenAI explanations:
- Set `LLM_PROVIDER=openai`
- Set `OPENAI_API_KEY=...`

## Tests
Backend:
- `pytest`

Frontend:
- `cd frontend && npm install && npm test`

## Notes (MVP Safety)
- No writes to ERP: suggestions are guidance only.
- Audit trail is append-only and hash-chained.
- Exports are stored in document store and streamed to the browser.
