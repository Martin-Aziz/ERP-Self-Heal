#!/usr/bin/env bash
set -euo pipefail

API_BASE=${API_BASE:-http://localhost:8000}

echo "Health…"
curl -sS "$API_BASE/api/health" | cat
echo

echo "Ingest sample pack (generates mock exports + PDF + email)…"
curl -sS -X POST "$API_BASE/api/ingestion/ingest-sample" | cat
echo

echo "List issues…"
curl -sS "$API_BASE/api/issues" | cat
echo

echo "Export audit CSV (saved to ./audit_export.csv)…"
curl -sS -X POST "$API_BASE/api/exports/audit.csv" -o audit_export.csv
echo "Wrote audit_export.csv"

echo "Export audit PDF (saved to ./audit_export.pdf)…"
curl -sS -X POST "$API_BASE/api/exports/audit.pdf" -o audit_export.pdf
echo "Wrote audit_export.pdf"
