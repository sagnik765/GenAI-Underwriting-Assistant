from __future__ import annotations

import argparse
import json

from src.config import load_config
from src.orchestrator import UnderwritingOrchestrator


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="GenAI Underwriting Assistant")
    parser.add_argument("--mode", choices=["ask", "eval"], default="ask")
    parser.add_argument("--query", default=None, help="Underwriter question (mode=ask)")
    parser.add_argument("--top-k", type=int, default=None, help="Number of clauses to retrieve")
    parser.add_argument("--line-of-business", default=None,
                         help="Restrict retrieval to AUTO, PROPERTY, GL, APPETITE, or EXCLUSIONS")
    parser.add_argument("--guidelines", default=None, help="Path to guideline markdown directory")
    parser.add_argument("--eval-set", default=None, help="Path to eval_questions.jsonl (mode=eval)")
    parser.add_argument("--config", default=None, help="Path to YAML config")
    parser.add_argument("--output", default=None, help="Write results to JSON file")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    config = load_config(args.config)
    orchestrator = UnderwritingOrchestrator(config)
    orchestrator.load_corpus(args.guidelines)

    if args.mode == "ask":
        if not args.query:
            raise SystemExit("--query is required when --mode=ask")
        results = orchestrator.ask(
            args.query,
            top_k=args.top_k,
            line_of_business=args.line_of_business,
        )
    else:
        results = orchestrator.evaluate(args.eval_set, top_k=args.top_k)

    payload = json.dumps(results, indent=2)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(payload)
    else:
        print(payload)


if __name__ == "__main__":
    main()
