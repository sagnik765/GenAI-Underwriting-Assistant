from __future__ import annotations

from typing import Any, Dict, List

from src.agents.base import AgentResult, BaseAgent
from src.config import AppConfig

_PRIORITY = {"decline": 3, "refer": 2, "exclusion_noted": 1, "informational": 0}


class AppetiteAgent(BaseAgent):
    """Flags decline / referral / exclusion signals in the retrieved clauses.

    This does not classify risk itself — it reads the signal phrases the
    guideline authors already wrote ("Mandatory Decline", "refer to an
    underwriter", "outside appetite") and surfaces them as a structured
    recommendation, so a decline trigger buried in clause 3 of 4 retrieved
    results doesn't get missed in a wall of text.
    """

    name = "appetite"

    def __init__(self, config: AppConfig):
        self.config = config

    def _classify(self, text: str) -> str:
        lowered = text.lower()
        if any(p in lowered for p in self.config.agents.decline_signal_phrases):
            return "decline"
        if any(p in lowered for p in self.config.agents.referral_signal_phrases):
            return "refer"
        if any(p in lowered for p in self.config.agents.exclusion_signal_phrases):
            return "exclusion_noted"
        return "informational"

    def run(self, payload: Dict[str, Any]) -> AgentResult:
        matches: List[Dict[str, Any]] = payload.get("matches", [])

        flagged = []
        for match in matches:
            haystack = f"{match['section_title']} {match['clause_title']} {match['text']}"
            signal = self._classify(haystack)
            flagged.append({
                "clause_id": match["clause_id"],
                "signal": signal,
            })

        overall = "informational"
        if flagged:
            overall = max((f["signal"] for f in flagged), key=lambda s: _PRIORITY[s])

        return AgentResult(
            name=self.name,
            outputs={
                "overall_signal": overall,
                "clause_signals": flagged,
                "requires_human_review": overall in ("decline", "refer"),
            },
        )
