from __future__ import annotations

from pydantic import BaseModel


class DashboardKpis(BaseModel):
    openIssues: int
    estimatedHoursSaved: float
    estimatedCostAvoided: float


class DashboardOut(BaseModel):
    kpis: DashboardKpis
    trend: list[dict]
    recentIssues: list[dict]
