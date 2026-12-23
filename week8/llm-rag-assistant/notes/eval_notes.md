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

## V2: inline the docs_src code (one change)

**Hypothesis.** The baseline failed mostly because the FastAPI markdown holds include lines such as `{* ../../docs_src/... *}` instead of code, so the index had no code. 7 of 14 answerable baseline answers said the code example "isn't included". Putting the code into the indexed text should fix that.

**Change.** `index_docs.py --inline-code <docs_src>` replaces each include line with the code file. Nothing else changed (same k=5, MAX_DISTANCE 0.6, max_tokens 1500, same 20 questions, one run each).

**Attempt 1 (did not work).** Inlining the whole file at every reference gave 2,201 chunks and 238 exact duplicate chunks (74 repeated texts, one repeated 10 times; `oauth2-scopes.md` had 88 chunks but only 36 distinct). On the 15-question retrieval set it scored worse than baseline, and q14's top 3 were three identical hits at distance 0.430. Duplicates crowd out other passages in the top k.

**Attempt 2 (kept).** Inline the whole file the first time per page. Later references on the same page inline only the `hl[...]` highlighted lines, with `# ...` gap markers. Result: 303 files inlined in full, 147 repeat references as highlighted lines, 0 missing, 1,929 chunks, and 13 exact repeats (the same as baseline). Collection `docs_800_norelease_code_once`.

**Free retrieval check (15 questions, k=3).**

| Collection | page@1 | page@3 | phrase@1 | phrase@3 |
|---|---|---|---|---|
| docs_800_norelease (baseline) | 11/15 | 13/15 | 3/15 | 6/15 |
| code, whole file every time | 10/15 | 12/15 | 2/15 | 3/15 |
| code_once | 11/15 | 13/15 | 2/15 | 5/15 |

q14 came back, and q03 lost its phrase hit.

**20-question answer eval.**

| | Baseline | V2 | Change |
|---|---|---|---|
| Score | 15.5 / 20 (77.5%) | 18.0 / 20 (90.0%) | +2.5 points |
| lookup | 2.5/4 | 4.0/4 | up |
| how_to | 3.0/4 | 3.0/4 | same |
| paraphrase | 3.0/3 | 3.0/3 | same |
| multi_passage | 1.0/3 | 2.0/3 | up |
| unanswerable | 4/4 | 4/4 | same |
| false_premise | 2/2 | 2/2 | same |
| Failure types | retrieval_miss 3, incomplete 3 | incomplete 3, retrieval_miss 1 | |
| Cost | $0.0759 | $0.0894 | +18% |
| Tokens (in / out) | 18,566 / 3,875 | 19,862 / 4,963 | out +28% |

What moved: p01 0 to 1, p02 0.5 to 1, p13 0 to 0.5, p14 0 to 0.5. All 14 answerable questions are now answered, with no wrong refusals. The unanswerable and false-premise questions behaved the same (6 of 6). Nothing got worse. p11's extra "finally" detail was checked and is grounded (`testing-lifespan.md` line 15).

**Why cost rose.** More questions are answered rather than refused (14 vs 11), and the answers include code, so output tokens rise.

**Limits (be honest about these).**
- 20 questions, one run each. The model has no temperature setting here, so answers vary between runs. A 2.5-point gain is about 3 half-marks, so treat it as a direction, not a precise number.
- p05 and p07 are unchanged at 0.5. The code is in the index, but its chunk did not reach the top 5, so the answer still says no example is given. Inlining helps but does not fully close the gap.
- The scoring was done by me reading the answers against the reference answers, then reviewed by the learner (p13 was reclassified from incomplete to retrieval_miss).
- The retrieval-only set slightly disagrees (phrase@3 5/15 vs 6/15 for baseline), so the gain shows in answers, not in every retrieval metric.

**Next idea (not done).** For p05 and p07, try k=8 or a query rewrite, and measure the cost.
