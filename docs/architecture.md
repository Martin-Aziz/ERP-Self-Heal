# ERP-Self-Heal MVP Architecture

This document describes the MVP architecture implemented in this repository.

## Goals
- Read-only to ERP exports (ingest only).
- Deterministic detection + high-confidence suggestions.
- Audit-ready review trail and exports.

## Runtime components
- FastAPI backend (Python)
- PostgreSQL (normalized ledger + issues + audit trail)
- MinIO (S3-compatible document store)
- React frontend (Vite)
