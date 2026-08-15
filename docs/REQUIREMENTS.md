# Business Requirements Document — GenAI Underwriting Assistant

**Audience:** Underwriting operations leadership, evaluating whether to pilot this tool
with a small group of underwriters.
**Status:** Prototype requirements, written for a portfolio case study. Not a real
carrier engagement.

## 1. Business problem

Underwriters answer eligibility, appetite, and coverage questions dozens of times a day by
searching PDF or intranet-hosted guideline manuals. Two costs result:

- **Time**: manual search across multiple line-of-business documents slows quote turnaround,
  especially for less-tenured underwriters still learning where things live.
- **Inconsistency**: two underwriters searching the same manual can land on different clauses,
  or miss a cross-referenced exclusion in a different document (e.g., a GL question that is
  actually answered in the cross-line exclusions reference).

## 2. Objective

Give underwriters a single question box that returns the specific clause(s) that answer their
question, with a plain citation they can verify themselves — not a black-box yes/no.

## 3. In scope

- Retrieval and citation across the five guideline documents in `data/guidelines/`: auto,
  commercial property, general liability, cross-line appetite, cross-line exclusions.
- A visible decline / referral / exclusion flag when the matched clause(s) signal one.
- A CLI and an HTTP API (`/ask`), so the tool can be used standalone or embedded in another
  internal application.

## 4. Out of scope (for this prototype)

- Binding authority or automated decisioning. The tool surfaces guideline text; it does not
  approve, decline, or price anything.
- Ingesting real, unredacted carrier manuals (this prototype ships with sample guidelines
  only — see [Security and Responsible Use](../README.md#security-and-responsible-use)).
- State-specific rate manual content, which this prototype's guidelines explicitly defer to
  (see `AUTO-2.3`).

## 5. Functional requirements

| ID | Requirement | Acceptance criteria |
| --- | --- | --- |
| FR-1 | Underwriter can submit a free-text question and receive matching clauses | Returns at least one clause with a `clause_id` for in-corpus questions |
| FR-2 | Every answer includes a citation an underwriter can independently verify | `citations` field always populated when `matches` is non-empty |
| FR-3 | Underwriter can filter by line of business | `line_of_business` request parameter restricts matches to that line |
| FR-4 | System flags decline/referral/exclusion signals without being asked | `appetite.overall_signal` and `appetite.requires_human_review` returned on every `/ask` call |
| FR-5 | System works with no GenAI provider configured | `answer_mode: "extractive"` by default; verified in `tests/test_pipeline.py::test_answer_defaults_to_extractive_mode` |
| FR-6 | System never fabricates a clause | LLM prompt (see [Prompt Library](PROMPT_LIBRARY.md)) restricts the model to the retrieved context only, with an explicit instruction to say what's missing rather than invent an answer |

## 6. Non-functional requirements

| ID | Requirement | Rationale |
| --- | --- | --- |
| NFR-1 | Core retrieval and answer path must run with no external network call | Underwriting floors cannot depend on a third-party API being up to answer a basic eligibility question |
| NFR-2 | Response time under 1 second for the deterministic path | Matches the "quick lookup" use case; not a batch job |
| NFR-3 | Every retrieval result is traceable to a specific document and clause | Required for audit and for underwriter trust in the tool |

## 7. Stakeholders and RACI

| Activity | Underwriting Manager | Compliance | Engineering |
| --- | --- | --- | --- |
| Approve guideline corpus content for ingestion | A | C | I |
| Approve enabling the OpenAI synthesis layer | A | R | C |
| Maintain decline/referral/exclusion phrase taxonomy | R | C | I |
| Own retrieval quality (eval hit-rate) | I | I | R/A |

*(R = Responsible, A = Accountable, C = Consulted, I = Informed)*

## 8. Open questions for a real pilot

1. Who owns updating the corpus when a guideline changes mid-quarter, and how is a stale
   citation caught before an underwriter relies on it?
2. What is the escalation path when `requires_human_review` is true — does the tool block
   quoting, or only display a warning?
3. Should retrieval be restricted to the underwriter's assigned line(s) of business by
   default, to reduce the chance of a plausible-looking but wrong cross-line match?
