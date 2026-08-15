# Architecture

## Design principle: deterministic-first, GenAI-optional

Every answer this system returns is grounded in retrieved guideline clauses, and every
answer is producible with **zero external API calls**. The optional OpenAI layer only
rewrites the same retrieved clauses into more readable prose — it never introduces
information that wasn't already in the corpus, and its unavailability (no key, no
network, an API error) is a normal, silently-handled state rather than a failure.

This mirrors the pattern used in the companion [Ai-Claims-Fraud-Detection](../../Ai-Claims-Fraud-Detection)
project: `genai_enabled` defaults to `false`, and every LLM call site has a deterministic
fallback that runs first or runs instead.

## Pipeline

```mermaid
flowchart LR
    DOCS[Guideline Markdown\nclause-numbered] --> ING[Ingestion Agent]
    ING --> CHUNKS[Clause Chunks\ndoc/section/clause metadata]
    CHUNKS --> IDX[Retrieval Agent\nTF-IDF index]
    Q[Underwriter Question] --> IDX
    IDX --> MATCHES[Top-k Clauses + Scores]
    MATCHES --> APP[Appetite Agent\ndecline/refer/exclusion signals]
    MATCHES --> ANS[Answer Agent]
    ANS --> DET[Deterministic\nExtractive Answer]
    ANS -.optional, genai_enabled=true.-> LLM[OpenAI\nGrounded Synthesis]
    LLM -.falls back on any error.-> DET
    DET --> OUT[Answer + Citations + Appetite Flag]
    APP --> OUT
    OUT --> API[FastAPI / CLI]
    API --> USER[Underwriter]
```

## Request flow

```mermaid
sequenceDiagram
    participant U as Underwriter
    participant O as Orchestrator
    participant R as Retrieval Agent
    participant AP as Appetite Agent
    participant AN as Answer Agent
    participant L as OpenAI (optional)

    U->>O: ask(question)
    O->>R: search(question, top_k)
    R-->>O: ranked clauses + cosine scores
    O->>AP: classify(clauses)
    AP-->>O: decline / refer / exclusion_noted / informational
    O->>AN: build_answer(question, clauses)
    AN->>AN: extractive answer (always computed)
    alt genai_enabled and OPENAI_API_KEY set
        AN->>L: grounded synthesis prompt (clauses only)
        L-->>AN: cited summary, or failure
        AN->>AN: use LLM summary if present, else keep extractive
    end
    AN-->>O: answer + mode + citations
    O-->>U: answer, citations, appetite flag, disclaimer
```

## Why TF-IDF instead of an embedding API for retrieval

Retrieval is the layer every downstream answer depends on, so it is built to run
identically in a CI runner, an offline demo, and production — with no vector database,
no embedding API quota, and no per-query cost. `TfidfVectorizer` + cosine similarity is
enough to get 100% hit-rate@4 on the labeled eval set in `data/sample/eval_questions.jsonl`
(see [Evaluation](../README.md#evaluation) in the README). A managed embedding model would
likely improve recall on more loosely-worded questions; it is a natural swap-in behind the
same `RetrievalAgent.index()` / `.run()` interface, not a rewrite.

## Repository structure

```text
src/agents/       IngestionAgent, RetrievalAgent, AppetiteAgent, AnswerAgent, EvaluationAgent
src/utils/        Clause-aware markdown chunking, citation formatting, optional OpenAI adapter
src/orchestrator.py  Wires agents together for both the CLI and the API
src/main.py       CLI: ask a question or run the retrieval evaluation
src/api.py        FastAPI delivery layer (/ask, /health)
data/guidelines/  The clause-numbered corpus (5 sample guideline documents)
data/sample/      Labeled eval_questions.jsonl for retrieval evaluation
docs/             This document, agent responsibilities, requirements doc, prompt library
scripts/          Convenience wrappers for asking a question and running eval from the shell
tests/            Pipeline tests covering ingestion, retrieval, appetite flagging, evaluation
```
