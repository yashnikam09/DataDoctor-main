"""Optional, evidence-bounded LLM enrichment."""
from __future__ import annotations

import httpx

from app.core.config import settings


def enrich_with_llm(question: str, result: dict) -> str | None:
    """The model may explain supplied evidence, but never supplies SQL or a verdict."""
    if not settings.openai_api_key:
        return None
    prompt = (
        "Explain this data-quality result in at most two sentences. Do not invent facts, "
        "definitions, numbers, SQL, or recommendations.\n"
        f"Question: {question}\nVerdict: {result['verdict']}\nAnswer: {result['answer']}\n"
        f"Warnings: {' | '.join(result['warnings'])}\nContext: {' | '.join(result['context_used'])}"
    )
    try:
        response = httpx.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {settings.openai_api_key}"},
            json={"model": settings.openai_model, "messages": [{"role": "user", "content": prompt}], "temperature": 0.1, "max_tokens": 120},
            timeout=12,
        )
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"].strip()
    except (httpx.HTTPError, KeyError, IndexError, TypeError):
        return None
