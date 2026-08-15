from __future__ import annotations

from typing import Any, Dict, List

from src.agents.base import AgentResult, BaseAgent
from src.config import AppConfig
from src.utils.citations import format_citation, format_extractive_answer
from src.utils.openai_answer import OpenAIGroundedAnswer


class AnswerAgent(BaseAgent):
    """Produces the underwriter-facing answer: extractive by default, LLM-assisted opt-in.

    The deterministic extractive answer is always computed first and is what
    ships when genai_enabled is false, when no API key is configured, or when
    the OpenAI call fails for any reason. The LLM path only ever adds a more
    readable summary layered on top of the same retrieved clauses — it never
    replaces the citations.
    """

    name = "answer"

    def __init__(self, config: AppConfig):
        self.config = config
        self._openai = OpenAIGroundedAnswer(config.agents.genai_model)

    def _eligible_for_llm(self) -> bool:
        if not self.config.agents.genai_enabled:
            return False
        if self.config.agents.genai_provider != "openai":
            return False
        return self._openai.available()

    def run(self, payload: Dict[str, Any]) -> AgentResult:
        question = payload["query"]
        matches: List[Dict[str, Any]] = payload.get("matches", [])

        extractive = format_extractive_answer(matches)
        citations = [format_citation(m) for m in matches]

        result = {
            "answer": extractive,
            "answer_mode": "extractive",
            "citations": citations,
            "disclaimer": self.config.agents.genai_disclaimer,
        }

        if matches and self._eligible_for_llm():
            llm_answer = self._openai.answer(question, matches)
            if llm_answer:
                result["answer"] = llm_answer
                result["answer_mode"] = "openai_grounded"
                result["extractive_answer"] = extractive

        return AgentResult(name=self.name, outputs=result)
