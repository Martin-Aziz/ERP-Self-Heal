from __future__ import annotations

import json
from dataclasses import dataclass

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.llm_cache import LlmCache
from app.utils.hash_utils import sha256_hex
from app.utils.json_utils import dumps_canonical


@dataclass
class LlmExplanation:
    text: str
    confidence: float
    provider: str


class LlmService:
    """LLM orchestration for explanations only.

    Key MVP constraint: suggestions remain deterministic + thresholded.
    """

    def explain_issue(self, db: Session, *, issue_type: str, title: str, evidence: dict) -> LlmExplanation:
        payload = {"issueType": issue_type, "title": title, "evidence": evidence}
        cache_key = sha256_hex(dumps_canonical({"provider": settings.llm_provider, "payload": payload}))

        cached = db.scalar(select(LlmCache).where(LlmCache.cache_key == cache_key).limit(1))
        if cached:
            data = json.loads(cached.response_json)
            return LlmExplanation(text=data.get("text", ""), confidence=float(data.get("confidence", 0.0)), provider=cached.provider)

        if settings.llm_provider == "openai" and settings.openai_api_key:
            res = self._openai_explain(payload)
        else:
            res = self._stub_explain(payload)

        db.add(
            LlmCache(
                cache_key=cache_key,
                provider=res.provider,
                response_json=dumps_canonical({"text": res.text, "confidence": res.confidence}),
            )
        )
        db.commit()
        return res

    def _stub_explain(self, payload: dict) -> LlmExplanation:
        # Deterministic, low-risk explanation.
        issue_type = payload.get("issueType")
        evidence = payload.get("evidence") or {}
        headline = f"Finding detected by deterministic rule: {issue_type}."
        bullets = []
        for k, v in list(evidence.items())[:8]:
            bullets.append(f"- {k}: {v}")
        text = headline + "\n" + "\n".join(bullets)
        return LlmExplanation(text=text.strip(), confidence=0.55, provider="stub")

    def _openai_explain(self, payload: dict) -> LlmExplanation:
        # Low-token prompt; context is already sliced to evidence.
        prompt = (
            "You are a finance-operations assistant. Explain the inconsistency finding in plain language for an auditor. "
            "Cite the evidence fields explicitly. If evidence is insufficient, say so.\n\n"
            f"Finding:\n{json.dumps(payload, indent=2)}\n\n"
            "Return JSON with keys: text (string), confidence (0..1)."
        )

        headers = {"Authorization": f"Bearer {settings.openai_api_key}", "Content-Type": "application/json"}
        body = {
            "model": "gpt-4o-mini",
            "messages": [
                {"role": "system", "content": "You output only valid JSON."},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.2,
        }
        with httpx.Client(timeout=20.0) as client:
            r = client.post("https://api.openai.com/v1/chat/completions", headers=headers, json=body)
            r.raise_for_status()
            msg = r.json()["choices"][0]["message"]["content"]
        try:
            data = json.loads(msg)
            return LlmExplanation(text=str(data.get("text", "")).strip(), confidence=float(data.get("confidence", 0.0)), provider="openai")
        except Exception:
            return LlmExplanation(text=str(msg).strip(), confidence=0.4, provider="openai")
