from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional
import os

import yaml


@dataclass
class DataConfig:
    guidelines_dir: str = "data/guidelines"
    eval_path: str = "data/sample/eval_questions.jsonl"


@dataclass
class RetrievalConfig:
    vectorizer: str = "tfidf"  # tfidf only for now; kept configurable like the sibling project
    max_features: int = 8000
    top_k: int = 4
    min_score: float = 0.05  # matches below this cosine similarity are treated as no-match


@dataclass
class AgentConfig:
    decline_signal_phrases: List[str] = field(default_factory=lambda: [
        "mandatory decline",
        "decline coverage",
        "not eligible",
    ])
    referral_signal_phrases: List[str] = field(default_factory=lambda: [
        "mandatory referral",
        "refer to",
        "requires underwriting manager",
        "underwriting manager referral",
    ])
    exclusion_signal_phrases: List[str] = field(default_factory=lambda: [
        "exclude",
        "excluded",
        "outside appetite",
        "not available",
    ])
    genai_disclaimer: str = (
        "Model-generated summary for underwriter review only; not a binding coverage "
        "or eligibility decision. Verify every citation against the source clause."
    )
    genai_enabled: bool = False
    genai_provider: str = "openai"
    genai_model: str = "gpt-5.2"


@dataclass
class AppConfig:
    data: DataConfig = field(default_factory=DataConfig)
    retrieval: RetrievalConfig = field(default_factory=RetrievalConfig)
    agents: AgentConfig = field(default_factory=AgentConfig)


def load_config(path: Optional[str] = None) -> AppConfig:
    if path is None:
        return AppConfig()

    if not os.path.exists(path):
        raise FileNotFoundError(f"Config not found: {path}")

    with open(path, "r", encoding="utf-8") as f:
        raw = yaml.safe_load(f) or {}

    data_cfg = DataConfig(**raw.get("data", {}))
    retrieval_cfg = RetrievalConfig(**raw.get("retrieval", {}))
    agent_cfg = AgentConfig(**raw.get("agents", {}))
    return AppConfig(data=data_cfg, retrieval=retrieval_cfg, agents=agent_cfg)
