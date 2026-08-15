from __future__ import annotations

from typing import Any, Dict, List

from src.agents.base import AgentResult, BaseAgent
from src.agents.retrieval_agent import RetrievalAgent
from src.config import AppConfig


class EvaluationAgent(BaseAgent):
    """Measures retrieval quality against a labeled question/clause eval set.

    This is retrieval evaluation, not answer evaluation: it checks whether the
    right clause was surfaced at all, which is the ceiling on answer quality
    regardless of whether the extractive or LLM-assisted path is used.
    """

    name = "evaluation"

    def __init__(self, config: AppConfig):
        self.config = config

    def run(self, payload: Dict[str, Any]) -> AgentResult:
        retrieval_agent: RetrievalAgent = payload["retrieval_agent"]
        eval_set: List[Dict[str, Any]] = payload["eval_set"]
        top_k = int(payload.get("top_k", self.config.retrieval.top_k))

        details = []
        hits = 0
        reciprocal_ranks = []

        for item in eval_set:
            question = item["question"]
            expected = set(item["expected_clause_ids"])
            matches = retrieval_agent.run({"query": question, "top_k": top_k}).outputs["matches"]
            retrieved_ids = [m["clause_id"] for m in matches]

            rank = None
            for i, clause_id in enumerate(retrieved_ids, start=1):
                if clause_id in expected:
                    rank = i
                    break

            hit = rank is not None
            hits += int(hit)
            reciprocal_ranks.append(1.0 / rank if hit else 0.0)

            details.append({
                "question": question,
                "expected_clause_ids": sorted(expected),
                "retrieved_clause_ids": retrieved_ids,
                "hit": hit,
                "rank": rank,
            })

        total = len(eval_set) or 1
        return AgentResult(
            name=self.name,
            outputs={
                "hit_rate_at_k": hits / total,
                "mean_reciprocal_rank": sum(reciprocal_ranks) / total,
                "top_k": top_k,
                "total_questions": len(eval_set),
                "details": details,
            },
        )
