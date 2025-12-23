from __future__ import annotations

import json


def parse_json_bytes(content: bytes) -> list[dict]:
    data = json.loads(content.decode("utf-8"))
    if isinstance(data, list):
        return [x for x in data if isinstance(x, dict)]
    if isinstance(data, dict) and "items" in data and isinstance(data["items"], list):
        return [x for x in data["items"] if isinstance(x, dict)]
    if isinstance(data, dict):
        return [data]
    return []
