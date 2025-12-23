# Sample Data

This MVP generates deterministic sample data at runtime via:
- `POST /api/ingestion/ingest-sample`

Why runtime generation?
- Avoid committing large binaries (PDF/Excel) while still exercising PDF/Excel/email ingestion.
- Keep the sample deterministic and testable.

If you want static files instead, add them under `data/sample/` and call `POST /api/ingestion/upload`.
