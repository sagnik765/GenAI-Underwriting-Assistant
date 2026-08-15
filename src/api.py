from __future__ import annotations

from typing import Any, Dict, List, Optional
import os

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from src.config import load_config
from src.orchestrator import UnderwritingOrchestrator


class AskRequest(BaseModel):
    query: str
    top_k: Optional[int] = None
    line_of_business: Optional[str] = None


class AskResponse(BaseModel):
    query: str
    matches: List[Dict[str, Any]]
    appetite: Dict[str, Any]
    answer: str
    answer_mode: str
    citations: List[str]
    disclaimer: str


app = FastAPI(title="GenAI Underwriting Assistant API", version="1.0")

_config = load_config(os.getenv("UW_CONFIG"))
_orchestrator = UnderwritingOrchestrator(_config)


@app.on_event("startup")
def startup() -> None:
    guidelines_dir = os.getenv("UW_GUIDELINES_DIR")
    _orchestrator.load_corpus(guidelines_dir)


@app.get("/health")
def health() -> Dict[str, Any]:
    return {
        "status": "ok",
        "corpus_ready": _orchestrator.ready,
        "genai_enabled": _config.agents.genai_enabled,
        "genai_provider": _config.agents.genai_provider,
    }


@app.post("/ask", response_model=AskResponse)
def ask(payload: AskRequest) -> Dict[str, Any]:
    if not payload.query.strip():
        raise HTTPException(status_code=400, detail="query must not be empty")

    result = _orchestrator.ask(
        payload.query,
        top_k=payload.top_k,
        line_of_business=payload.line_of_business,
    )
    return result
