from __future__ import annotations

from typing import Any, Dict, List

from src.agents.base import AgentResult, BaseAgent
from src.config import AppConfig
from src.utils.chunking import Clause, load_guideline_corpus


class IngestionAgent(BaseAgent):
    """Loads and clause-chunks the underwriting guideline corpus.

    This is the only agent that touches the filesystem. Everything downstream
    operates on the in-memory list of Clause dicts, which keeps retrieval and
    answer generation testable without real files.
    """

    name = "ingestion"

    def __init__(self, config: AppConfig):
        self.config = config

    def run(self, payload: Dict[str, Any]) -> AgentResult:
        guidelines_dir = payload.get("guidelines_dir", self.config.data.guidelines_dir)
        clauses: List[Clause] = load_guideline_corpus(guidelines_dir)
        if not clauses:
            raise ValueError(f"No clauses parsed from guideline corpus at {guidelines_dir}")
        return AgentResult(
            name=self.name,
            outputs={"clauses": [c.as_dict() for c in clauses]},
        )
