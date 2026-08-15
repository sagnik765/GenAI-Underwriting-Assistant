"""Run the labeled retrieval evaluation and print a readable report.

Usage:
    python scripts/run_eval.py
"""
from __future__ import annotations

import sys

sys.path.insert(0, ".")

from src.config import load_config  # noqa: E402
from src.orchestrator import UnderwritingOrchestrator  # noqa: E402


def main() -> None:
    orchestrator = UnderwritingOrchestrator(load_config(None))
    orchestrator.load_corpus()
    report = orchestrator.evaluate()

    print(f"Questions:            {report['total_questions']}")
    print(f"Hit rate @ k={report['top_k']}:      {report['hit_rate_at_k']:.2%}")
    print(f"Mean reciprocal rank: {report['mean_reciprocal_rank']:.3f}\n")

    for detail in report["details"]:
        status = "OK  " if detail["hit"] else "MISS"
        rank = detail["rank"] if detail["rank"] is not None else "-"
        print(f"[{status}] rank={rank} expected={detail['expected_clause_ids']} "
              f"got={detail['retrieved_clause_ids']}")
        print(f"        {detail['question']}")


if __name__ == "__main__":
    main()
