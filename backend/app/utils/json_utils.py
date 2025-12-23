from __future__ import annotations

import json
from typing import Any


def dumps_canonical(obj: Any) -> str:
    """Canonical JSON to make audit hashing stable and export-friendly."""
    return json.dumps(obj, separators=(",", ":"), sort_keys=True, ensure_ascii=False)


def loads_json(s: str | None) -> Any:
    if not s:
        return None
    return json.loads(s)
