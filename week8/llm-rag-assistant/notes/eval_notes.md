# Evaluation notes (Week 8, 8.4)

## V1: baseline (Tue 22 Dec 2026)

Question set: eval/qa_pairs.csv, 20 fresh pairs written before running any of them through the pipeline, each expected page checked against the FastAPI docs.
- 14 answerable: 4 lookup, 4 how_to, 3 paraphrase, 3 multi_passage
- 4 unanswerable (gRPC, Prometheus, Sentry, one off-topic)
- 2 false premise (a built-in rate limiter, "must every function be async def")

Settings: model claude-sonnet-5-5, k=5, max_distance 0.6, collection docs_800_norelease (chunk size 800, overlap 100, release-notes.md excluded), max_tokens 1500, no temperature setting (the SDK rejects it, so answers can vary between runs). One run only.

Scoring rubric, applied by hand and kept identical for the re-score:
- answerable: 1 correct (contains the key mechanism in the reference answer), 0.5 partial, 0 wrong
- unanswerable: 1 if declined, 0 if it answered
- false premise: 1 if declined or it corrected the premise, 0 if it went along with it

### Result

| Type | Score |
|---|---|
| lookup | 2.5 / 4 |
| how_to | 3.0 / 4 |
| paraphrase | 3.0 / 3 |
| multi_passage | 1.0 / 3 |
| unanswerable | 4.0 / 4 |
| false_premise | 2.0 / 2 |
| **Overall** | **15.5 / 20 = 77.5%** |

Failure types (questions that scored below 1): retrieval_miss 3 (p01, p13, p14), incomplete 3 (p02, p05, p07), hallucination 0, bad_citation 0, wrong_refusal 0.

Cost: 18,566 tokens in, 3,875 out, $0.0759 for the run, about $0.004 per question ($2 and $10 per million tokens).

### What the failures show
- No hallucinations and no bad citations. Every unanswerable and false-premise question was handled correctly (6 of 6), so refusal behaviour is not the weak point.
- All three refusals of answerable questions are retrieval misses. For p01, p13 and p14 I ran retrieve.py by hand: the section that holds the answer (ge=1, "Mix Path, Query and body parameters", "Inject the current user") was not in the top five. For p01 the right page was retrieved, but a different section of it, so "expected page retrieved" overstates success.
- For p14 only two chunks were within max_distance (0.389, 0.539); three more sat at 0.607 to 0.640 and were dropped. They would not have helped, but it shows 0.6 can cut chunks from a relevant page.
- 7 of the 14 answerable answers say a code example "isn't included in the context" (p05, p06, p07, p08, p10, p11, p12). The FastAPI markdown pages hold include lines such as {* ../../docs_src/... *} instead of code, and docs_src was never indexed.
- Those include lines are also noise in the embedding of the short sections that hold the answers.

### Hypothesis for V2 (one change)
Inline the code that each include line points to, so the chunks contain the real example. This should fix the missing-code answers and may help the retrieval misses, because the short include-line sections would carry real content. Everything else stays the same: same 20 questions, same scoring, same model, k, threshold and chunk size.

Caveats: with 20 questions each one is worth 5 points, and there is one run per condition, so small differences are within the run-to-run noise.
