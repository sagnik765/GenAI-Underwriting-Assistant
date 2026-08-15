from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

from src.agents.answer_agent import AnswerAgent
from src.agents.appetite_agent import AppetiteAgent
from src.agents.evaluation_agent import EvaluationAgent
from src.agents.ingestion_agent import IngestionAgent
from src.agents.retrieval_agent import RetrievalAgent
from src.config import AppConfig


class UnderwritingOrchestrator:
    def __init__(self, config: AppConfig):
        self.config = config
        self.ingestion_agent = IngestionAgent(config)
        self.retrieval_agent = RetrievalAgent(config)
        self.appetite_agent = AppetiteAgent(config)
        self.answer_agent = AnswerAgent(config)
        self.eval_agent = EvaluationAgent(config)
        self._ready = False

    def load_corpus(self, guidelines_dir: Optional[str] = None) -> int:
        ingestion_payload: Dict[str, Any] = {}
        if guidelines_dir is not None:
            ingestion_payload["guidelines_dir"] = guidelines_dir
        clauses = self.ingestion_agent.run(ingestion_payload).outputs["clauses"]
        self.retrieval_agent.index(clauses)
        self._ready = True
        return len(clauses)

    def ensure_ready(self) -> None:
        if not self._ready:
            self.load_corpus()

    @property
    def ready(self) -> bool:
        return self._ready

    def ask(self, query: str, top_k: Optional[int] = None,
             line_of_business: Optional[str] = None) -> Dict[str, Any]:
        self.ensure_ready()

        retrieval_payload: Dict[str, Any] = {"query": query}
        if top_k is not None:
            retrieval_payload["top_k"] = top_k
        if line_of_business is not None:
            retrieval_payload["line_of_business"] = line_of_business

        retrieval = self.retrieval_agent.run(retrieval_payload).outputs
        matches = retrieval["matches"]

        appetite = self.appetite_agent.run({"matches": matches}).outputs
        answer = self.answer_agent.run({"query": query, "matches": matches}).outputs

        return {
            "query": query,
            "matches": matches,
            "appetite": appetite,
            **answer,
        }

    def evaluate(self, eval_path: Optional[str] = None, top_k: Optional[int] = None) -> Dict[str, Any]:
        self.ensure_ready()
        path = eval_path or self.config.data.eval_path
        with open(path, "r", encoding="utf-8") as f:
            eval_set: List[Dict[str, Any]] = [json.loads(line) for line in f if line.strip()]

        payload: Dict[str, Any] = {
            "retrieval_agent": self.retrieval_agent,
            "eval_set": eval_set,
        }
        if top_k is not None:
            payload["top_k"] = top_k

        return self.eval_agent.run(payload).outputs
