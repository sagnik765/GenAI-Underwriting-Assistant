from __future__ import annotations

from typing import Any, Dict, List


def format_citation(match: Dict[str, Any]) -> str:
    return f"[{match['clause_id']}] {match['doc_title']} — {match['clause_title']}"


def format_extractive_answer(matches: List[Dict[str, Any]], max_clauses: int = 3) -> str:
    """Build a deterministic, fully-auditable answer from retrieved clauses only.

    No language model is involved: this is what the assistant returns when
    genai_enabled is false, or when the language-model path is unavailable.
    Every sentence traces to a clause_id an underwriter can look up directly.
    """
    if not matches:
        return (
            "No matching clause was found in the guideline corpus for this question. "
            "Escalate to an underwriter rather than guessing at coverage or eligibility."
        )

    lines = []
    for match in matches[:max_clauses]:
        citation = format_citation(match)
        snippet = match["text"].strip().split("\n")[0]
        lines.append(f"{citation}\n  {snippet}")

    return "Relevant guideline clauses:\n\n" + "\n\n".join(lines)
