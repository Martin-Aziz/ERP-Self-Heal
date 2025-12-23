from __future__ import annotations

from pydantic import BaseModel


class IngestionResult(BaseModel):
    status: str
    ingested: dict

