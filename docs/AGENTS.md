# Agent Responsibilities

| Agent | Input | Output | Notes |
| --- | --- | --- | --- |
| `IngestionAgent` | `guidelines_dir` | List of clause dicts (`doc_id`, `line_of_business`, `section_id`, `clause_id`, `clause_title`, `text`) | Only agent that touches the filesystem; parses `## SECTION` / `### CLAUSE-ID Title` markdown headers |
| `RetrievalAgent` | Clause list (via `.index()`), then `{query, top_k, line_of_business?}` | Ranked clauses with cosine similarity scores | TF-IDF over `clause_title + text`; stateful, holds the fitted vectorizer and matrix |
| `AppetiteAgent` | Retrieved clauses | `overall_signal` (`decline` / `refer` / `exclusion_noted` / `informational`), per-clause signals, `requires_human_review` | Reads the signal phrases guideline authors already wrote ("Mandatory Decline", "refer to") rather than re-deriving eligibility rules |
| `AnswerAgent` | Question + retrieved clauses | Extractive answer (always) and, when eligible, an OpenAI-grounded rewrite | LLM path is opt-in and falls back silently to the extractive answer on any error |
| `EvaluationAgent` | A `RetrievalAgent` instance + labeled eval set | `hit_rate_at_k`, `mean_reciprocal_rank`, per-question detail | Evaluates retrieval quality, which caps quality for both answer modes |

## Why appetite flagging is rule-based, not model-based

`AppetiteAgent` does not predict eligibility — it classifies text that retrieval already
surfaced, by checking for phrases the guideline authors used to signal decline, referral,
or exclusion decisions (`decline_signal_phrases`, `referral_signal_phrases`,
`exclusion_signal_phrases` in `config.yaml`). This keeps the flag fully auditable: an
underwriter can trace `overall_signal: "decline"` straight back to the clause and the exact
phrase that triggered it, which is the same reason the sibling fraud-detection project
keeps its rule-based `investigation_rules` and `subrogation_keywords` separate from the
learned fraud model.

## Where a real deployment would extend this

- **Retrieval**: swap `TfidfVectorizer` for a managed embedding model behind the same
  `RetrievalAgent` interface once paraphrase recall on real underwriter questions is
  measured and found lacking.
- **Corpus**: replace the sample markdown files with an ingestion job over the carrier's
  actual underwriting manual (PDF/Word), preserving the clause-ID citation contract.
- **Appetite**: promote `AppetiteAgent`'s phrase lists into a maintained taxonomy owned by
  underwriting operations, not engineering.
- **Answer**: add a "confidence" field derived from the top retrieval score so low-confidence
  answers are visually distinguished from high-confidence ones in the UI.
