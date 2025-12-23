from __future__ import annotations

import re


def normalize_vendor_name(name: str) -> str:
    s = name.strip().lower()
    s = re.sub(r"[^a-z0-9 ]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s
