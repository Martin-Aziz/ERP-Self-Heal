from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class IssueListItem(BaseModel):
    id: int
    issueType: str
    severity: str
    status: str
    title: str
    createdAt: datetime


class SuggestionOut(BaseModel):
    id: int
    suggestedAction: str
    suggestedPayload: dict[str, Any]
    reasoning: str
    confidence: float
    eligibleForAutoSuggest: bool


class ReviewDecisionOut(BaseModel):
    id: int
    decision: str
    comment: str | None
    decidedBy: str
    decidedAt: datetime


class IssueDetail(BaseModel):
    id: int
    issueType: str
    severity: str
    status: str
    entityType: str
    entityExternalId: str | None
    title: str
    description: str
    evidence: dict[str, Any]
    explanation: str | None
    explanationConfidence: float
    createdAt: datetime

    suggestions: list[SuggestionOut] = Field(default_factory=list)
    reviews: list[ReviewDecisionOut] = Field(default_factory=list)


class ReviewIn(BaseModel):
    decision: str  # approve|reject
    comment: str | None = None
    decidedBy: str | None = None
