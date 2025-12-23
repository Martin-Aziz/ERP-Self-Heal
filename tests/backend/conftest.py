import os
import sys
from pathlib import Path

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


def pytest_configure():
    # Reserved for future test-wide initialization.
    return

