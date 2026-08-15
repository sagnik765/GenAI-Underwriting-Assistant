from __future__ import annotations

import json

from src.config import load_config
from src.orchestrator import UnderwritingOrchestrator

SAMPLE_GUIDELINE = """# Sample Line Guidelines

Line of business: SAMPLE

## SAMPLE-1 Eligibility

### SAMPLE-1.1 Minimum Age
Applicants must be at least 18 years old to bind coverage under this program.

### SAMPLE-1.2 Prior Losses
Refer to an underwriter if the applicant has 2 or more losses in the trailing 3 years.

### SAMPLE-1.3 Excluded Activity
Decline coverage for any applicant engaged in commercial drone operation for hire.
"""


def _write_sample_corpus(tmp_path):
    guidelines_dir = tmp_path / "guidelines"
    guidelines_dir.mkdir()
    (guidelines_dir / "sample_guidelines.md").write_text(SAMPLE_GUIDELINE, encoding="utf-8")
    return str(guidelines_dir)


def test_ask_returns_grounded_citation(tmp_path):
    guidelines_dir = _write_sample_corpus(tmp_path)
    orchestrator = UnderwritingOrchestrator(load_config(None))
    orchestrator.load_corpus(guidelines_dir)

    result = orchestrator.ask("What is the minimum age to bind coverage?")

    assert result["matches"], "expected at least one retrieved clause"
    assert result["matches"][0]["clause_id"] == "SAMPLE-1.1"
    assert any("SAMPLE-1.1" in c for c in result["citations"])


def test_answer_defaults_to_extractive_mode(tmp_path):
    guidelines_dir = _write_sample_corpus(tmp_path)
    config = load_config(None)
    assert config.agents.genai_enabled is False

    orchestrator = UnderwritingOrchestrator(config)
    orchestrator.load_corpus(guidelines_dir)
    result = orchestrator.ask("What is the minimum age to bind coverage?")

    assert result["answer_mode"] == "extractive"


def test_appetite_agent_flags_decline_signal(tmp_path):
    guidelines_dir = _write_sample_corpus(tmp_path)
    orchestrator = UnderwritingOrchestrator(load_config(None))
    orchestrator.load_corpus(guidelines_dir)

    result = orchestrator.ask("Can we cover commercial drone operation for hire?")

    assert result["appetite"]["overall_signal"] == "decline"
    assert result["appetite"]["requires_human_review"] is True


def test_evaluation_agent_reports_perfect_hit_rate(tmp_path):
    guidelines_dir = _write_sample_corpus(tmp_path)
    eval_path = tmp_path / "eval_questions.jsonl"
    eval_rows = [
        {"question": "What is the minimum age to bind coverage?",
         "expected_clause_ids": ["SAMPLE-1.1"]},
        {"question": "When should an underwriter be asked to review prior losses?",
         "expected_clause_ids": ["SAMPLE-1.2"]},
    ]
    with open(eval_path, "w", encoding="utf-8") as f:
        for row in eval_rows:
            f.write(json.dumps(row) + "\n")

    orchestrator = UnderwritingOrchestrator(load_config(None))
    orchestrator.load_corpus(guidelines_dir)
    report = orchestrator.evaluate(str(eval_path))

    assert report["total_questions"] == 2
    assert report["hit_rate_at_k"] == 1.0
