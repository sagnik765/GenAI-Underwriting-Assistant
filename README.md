# GenAI Underwriting Assistant

**RAG prototype that answers underwriting eligibility and appetite questions from a
clause-numbered guideline corpus, with a citation for every claim.**

Every answer works with zero external API calls. An optional OpenAI layer can rewrite the
same retrieved clauses into more readable prose, but it is opt-in, strictly grounded in the
retrieved text, and falls back silently to the deterministic answer if disabled or unavailable.

## Problem Statement

Underwriters answer eligibility and coverage questions dozens of times a day by searching
PDF or intranet guideline manuals across several lines of business. That costs time, and it
produces inconsistent answers when two underwriters search the same manual differently or
miss a cross-referenced exclusion sitting in a different document.

This project tests whether a single question box can:

- retrieve the specific clause(s) that answer an underwriter's question, across five
  guideline documents spanning auto, commercial property, general liability, appetite, and
  exclusions;
- surface a decline / referral / exclusion signal without being asked;
- cite every answer back to a `clause_id` an underwriter can verify directly; and
- do all of the above without depending on a third-party API being available.

Full requirements are in [docs/REQUIREMENTS.md](docs/REQUIREMENTS.md).

## Architecture

```mermaid
flowchart LR
    DOCS[Guideline Markdown] --> ING[Ingestion Agent]
    ING --> IDX[Retrieval Agent\nTF-IDF]
    Q[Question] --> IDX
    IDX --> APP[Appetite Agent]
    IDX --> ANS[Answer Agent]
    ANS -->|default| DET[Extractive Answer]
    ANS -.opt-in.-> LLM[OpenAI Grounded Synthesis]
    LLM -.fallback.-> DET
    DET --> OUT[Answer + Citations + Flag]
    APP --> OUT
    OUT --> API[CLI / FastAPI]
```

Full pipeline and sequence diagrams: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).
Per-agent responsibilities: [docs/AGENTS.md](docs/AGENTS.md).

## Tech Stack

- Python, scikit-learn (TF-IDF retrieval), PyYAML
- FastAPI delivery layer, pytest + Ruff in GitHub Actions
- Optional OpenAI grounded-synthesis adapter with deterministic fallback

## Repository Structure

```text
src/agents/       Ingestion, retrieval, appetite flagging, answer synthesis, evaluation
src/utils/        Clause-aware markdown chunking, citation formatting, optional OpenAI adapter
data/guidelines/  Clause-numbered sample corpus: auto, property, GL, appetite, exclusions
data/sample/      Labeled eval_questions.jsonl for retrieval evaluation
docs/             Architecture, agent responsibilities, requirements doc, prompt library
scripts/          ask.py and run_eval.py convenience wrappers
tests/            Pipeline tests for ingestion, retrieval, appetite flagging, evaluation
```

## Quick Start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Ask a question (works out of the box, no API key required):

```bash
python -m src.main --mode ask --query "Is ridesharing covered under a standard personal auto policy?"
```

Or with the friendlier script output:

```bash
python scripts/ask.py "What triggers a mandatory decline on an auto application?"
```

Run the API:

```bash
uvicorn src.api:app --host 127.0.0.1 --port 8000
```

```bash
curl -s localhost:8000/ask -H 'content-type: application/json' \
  -d '{"query": "What is the standard coinsurance requirement on commercial property?"}'
```

## Evaluation

Retrieval quality is measured against 15 labeled questions in
[`data/sample/eval_questions.jsonl`](data/sample/eval_questions.jsonl), one per guideline
section, run with `top_k=4`:

```bash
python scripts/run_eval.py
```

```text
Questions:            15
Hit rate @ k=4:      100.00%
Mean reciprocal rank: 0.844
```

Hit rate of 100% means the correct clause was somewhere in the top 4 results for every
question; an MRR of 0.844 means it was usually, but not always, the very first result — worth
knowing before trusting `top_k=1` in a real pilot.

## Enabling the OpenAI synthesis layer

Disabled by default. To turn it on:

```bash
export OPENAI_API_KEY=sk-...
```

```yaml
# config.yaml
agents:
  genai_enabled: true
```

```bash
python -m src.main --mode ask --config config.yaml --query "..."
```

The response's `answer_mode` field will read `openai_grounded` instead of `extractive`, and
the original extractive answer is still included as `extractive_answer` for comparison. See
[docs/PROMPT_LIBRARY.md](docs/PROMPT_LIBRARY.md) for the exact prompt and tested edge cases.

## Testing

```bash
pytest -q
ruff check .
```

## Configuration

`config.yaml` controls the guideline corpus path, retrieval parameters (`top_k`, similarity
threshold), the decline/referral/exclusion signal phrases the appetite agent looks for, and
the OpenAI synthesis toggle. Keep `genai_enabled: false` until an approved provider and a
data-governance review are in place for whatever corpus you point this at.

## Security and Responsible Use

- The guideline corpus shipped in `data/guidelines/` is entirely sample content written for
  this portfolio project — it is not a real carrier's underwriting manual.
- No production policy, applicant, or claimant data belongs in this repository.
- This tool surfaces guideline text; it does not bind, decline, or price anything. Every
  response carries a disclaimer and `requires_human_review` flag for exactly that reason.
- Secrets are loaded from environment variables and are never required for the deterministic
  path — `OPENAI_API_KEY` is the only one, and it's optional.

## Current Limitations

- TF-IDF retrieval handles the eval set well but will miss questions phrased very differently
  from the guideline text; a real pilot should track failed searches to catch this.
- The appetite agent's decline/referral/exclusion taxonomy is phrase-based and only as good
  as the phrases configured in `config.yaml` — see [docs/AGENTS.md](docs/AGENTS.md).
- No authentication, rate limiting, or audit logging on the API — required before any
  non-local deployment.
- No confidence threshold on retrieval scores surfaced to the end user yet.

## Future Improvements

- Swap TF-IDF for a managed embedding model once real underwriter question logs exist to
  benchmark against.
- Add a confidence indicator derived from the top retrieval score.
- Promote the appetite phrase taxonomy to a config owned by underwriting operations.
- Add authentication and audit logging ahead of any real deployment.

## Disclaimer

This repository is a technical portfolio prototype using entirely fictional guideline
content. It must not be used for real underwriting decisions without legal, compliance, and
underwriting governance review, and a corpus of real, approved guideline content.
