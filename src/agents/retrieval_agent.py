from __future__ import annotations

from typing import Any, Dict, List, Optional

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from src.agents.base import AgentResult, BaseAgent
from src.config import AppConfig


class RetrievalAgent(BaseAgent):
    """TF-IDF clause retrieval — deterministic, local, and free to run.

    A managed embedding API would improve recall on paraphrased questions, but
    this program treats retrieval as the part of the system that must work
    with zero external dependencies and zero marginal cost per query, since it
    is the layer every answer (deterministic or LLM-assisted) depends on.
    """

    name = "retrieval"

    def __init__(self, config: AppConfig):
        self.config = config
        self._vectorizer: Optional[TfidfVectorizer] = None
        self._matrix = None
        self._clauses: List[Dict[str, Any]] = []

    def index(self, clauses: List[Dict[str, Any]]) -> None:
        self._clauses = clauses
        texts = [f"{c['clause_title']}. {c['text']}" for c in clauses]
        self._vectorizer = TfidfVectorizer(
            max_features=self.config.retrieval.max_features,
            stop_words="english",
            ngram_range=(1, 2),
        )
        self._matrix = self._vectorizer.fit_transform(texts)

    def is_indexed(self) -> bool:
        return self._vectorizer is not None and self._matrix is not None

    def run(self, payload: Dict[str, Any]) -> AgentResult:
        if not self.is_indexed():
            raise RuntimeError("RetrievalAgent.index() must be called before run()")

        query = payload["query"]
        top_k = int(payload.get("top_k", self.config.retrieval.top_k))
        line_of_business = payload.get("line_of_business")

        query_vec = self._vectorizer.transform([query])
        scores = cosine_similarity(query_vec, self._matrix).flatten()

        ranked = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)

        matches: List[Dict[str, Any]] = []
        for idx in ranked:
            score = float(scores[idx])
            if score < self.config.retrieval.min_score:
                break
            clause = self._clauses[idx]
            if line_of_business and clause["line_of_business"] != line_of_business:
                continue
            matches.append({**clause, "score": score})
            if len(matches) >= top_k:
                break

        return AgentResult(name=self.name, outputs={"matches": matches, "query": query})
