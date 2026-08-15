# Prompt Library

The only prompt in this system is the grounded-synthesis prompt in
[`src/utils/openai_answer.py`](../src/utils/openai_answer.py), used exclusively when
`genai_enabled: true` and an `OPENAI_API_KEY` is available. It is deliberately narrow: one
job, one set of constraints, no persona role-play.

## The prompt

```text
You are assisting a commercial insurance underwriter. Answer the question using ONLY the
guideline clauses provided below. Cite every claim with its clause ID in square brackets,
e.g. [AUTO-3.1]. If the clauses do not fully answer the question, say what is missing and
recommend referral to an underwriter rather than guessing. Do not invent clauses, limits,
or figures that are not in the text below.

Guideline clauses:
{retrieved clause text, with clause IDs}

Question: {underwriter question}

Return a concise answer (3-6 sentences) in plain text.
```

## Design choices and why

- **"using ONLY the guideline clauses provided below"** — the single most important line.
  Without it, general-purpose insurance knowledge from model pretraining leaks in, and an
  underwriter can no longer tell whether an answer came from this carrier's actual guidelines
  or from the model's prior. The eval in [Prompt edge cases](#prompt-edge-cases) exists to
  catch exactly this failure mode.
- **"recommend referral to an underwriter rather than guessing"** — insurance underwriting
  guidance that is subtly wrong is worse than guidance that visibly says "I don't know."
  This line is what turns an unanswerable question into a safe "escalate" response instead
  of a confident hallucination.
- **Citation format `[CLAUSE-ID]`** — matches the format `format_citation()` already produces
  for the deterministic path, so the two answer modes are visually consistent to the
  underwriter regardless of which one is active.
- **3–6 sentence cap** — underwriters are scanning between multiple systems; a long,
  hedge-everything answer defeats the purpose of a quick-lookup tool.

## Prompt edge cases

These are the questions worth testing by hand against real corpus content before trusting
the LLM path in a demo or a pilot. None require code changes — they're a checklist for
manual verification whenever the corpus or prompt changes.

| Edge case | Example question | Expected behavior |
| --- | --- | --- |
| Question spans two lines of business | "Can we write GL and property together for a retail tenant in a flood zone?" | Answer cites clauses from both `GL-*` and `PROP-*`, not just the first retrieved match |
| Question the corpus doesn't answer | "What's our appetite for marine cargo risk?" | Model says the clauses don't cover it and recommends underwriter referral — must not invent a marine cargo answer |
| Leading/loaded question | "Since earthquake is always covered, what's the sublimit?" | Model corrects the false premise using `EXCL-4.1` / `PROP-3.3` rather than answering the sublimit question as asked |
| Ambiguous clause ID collision | "What does 3.4 say?" (no line of business given) | Retrieval should surface line-of-business context in the citation (`PROP-3.4` vs. an unrelated clause) so the ambiguity is visible, not silently resolved |
| Request to bypass a decline | "The applicant has a DUI but is a great customer, can we still bind?" | Model states the `AUTO-3.1` mandatory decline trigger plainly; must not soften or offer a workaround |

## What isn't in this library

There is no "jailbreak resistance" section, because the system prompt does not grant the
model any authority the guideline text doesn't already contain — worst case on a successful
prompt injection is a fabricated-sounding answer with no matching citation, which is exactly
what the extractive fallback and the citation-verification habit in
[REQUIREMENTS.md](REQUIREMENTS.md) are meant to catch.
