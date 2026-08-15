"""Ask the underwriting assistant a question and print a human-readable answer.

Usage:
    python scripts/ask.py "Is ridesharing covered under a standard personal auto policy?"
"""
from __future__ import annotations

import sys

sys.path.insert(0, ".")

from src.config import load_config  # noqa: E402
from src.orchestrator import UnderwritingOrchestrator  # noqa: E402


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit('Usage: python scripts/ask.py "your question"')

    question = sys.argv[1]
    orchestrator = UnderwritingOrchestrator(load_config(None))
    orchestrator.load_corpus()
    result = orchestrator.ask(question)

    print(f"Q: {question}\n")
    print(f"[{result['appetite']['overall_signal'].upper()}]", end=" ")
    print("requires human review" if result["appetite"]["requires_human_review"] else "informational")
    print(f"\n{result['answer']}\n")
    print("Citations:")
    for citation in result["citations"]:
        print(f"  - {citation}")


if __name__ == "__main__":
    main()
