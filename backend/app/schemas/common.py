from __future__ import annotations

from pydantic import BaseModel


class ApiStatus(BaseModel):
    status: str
