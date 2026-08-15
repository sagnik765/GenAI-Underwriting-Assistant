from __future__ import annotations

from typing import Any, Dict, List, Optional
import os

from src.utils.optional import optional_import


class OpenAIGroundedAnswer:
    """Optional LLM synthesis layer, strictly grounded in retrieved clauses.

    Disabled unless genai_enabled is set in config AND an OPENAI_API_KEY is
    present AND the openai package is importable. Any failure at call time
    falls back to None so the orchestrator can use the deterministic
    extractive answer instead — the assistant never goes silent because a
    third-party API had an outage.
    """

    def __init__(self, model: str):
        self.model = model
        self._client = None
        self._available = False

        if not os.getenv("OPENAI_API_KEY"):
            return

        openai_mod, _ = optional_import("openai")
        if openai_mod is None:
            return

        try:
            from openai import OpenAI  # type: ignore

            self._client = OpenAI()
            self._available = True
        except Exception:
            self._client = None
            self._available = False

    def available(self) -> bool:
        return self._available and self._client is not None

    def answer(self, question: str, matches: List[Dict[str, Any]]) -> Optional[str]:
        if not self.available():
            return None

        context = "\n\n".join(
            f"Clause {m['clause_id']} ({m['doc_title']} — {m['clause_title']}):\n{m['text']}"
            for m in matches
        )

        prompt = (
            "You are assisting a commercial insurance underwriter. Answer the question "
            "using ONLY the guideline clauses provided below. Cite every claim with its "
            "clause ID in square brackets, e.g. [AUTO-3.1]. If the clauses do not fully "
            "answer the question, say what is missing and recommend referral to an "
            "underwriter rather than guessing. Do not invent clauses, limits, or figures "
            "that are not in the text below.\n\n"
            f"Guideline clauses:\n{context}\n\n"
            f"Question: {question}\n\n"
            "Return a concise answer (3-6 sentences) in plain text."
        )

        try:
            response = self._client.responses.create(
                model=self.model,
                input=prompt,
            )
            text = getattr(response, "output_text", None)
            if text:
                return str(text).strip()
        except Exception:
            return None
        return None
