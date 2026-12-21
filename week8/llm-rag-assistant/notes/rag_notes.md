# RAG Notes

- Instruct the model to abstain when retrieved context is insufficient.
- Surface source filenames and similarity scores in the Streamlit UI.


# RAG answer checks (R1, Mon 21 Dec)

Pipeline: retrieve from docs_800_norelease, drop chunks further than MAX_DISTANCE (0.6), send the rest to claude-sonnet-5-5 as numbered blocks, Claude cites block numbers, the source list is built in code from chunk metadata. Fixed refusal sentence: "I do not know based on the documentation."

Deviations from the plan:
- temperature is not set. The installed SDK (anthropic 2.23.0) rejected it in L2, so answers can vary between runs.
- max_tokens was 600 in the plan. I raised it to 1500. The model produces a thinking block before the answer, and thinking tokens count towards max_tokens, so q14 was cut off mid-sentence at 600 (stop_reason max_tokens).

## Eight questions at k=3

| Q | Result | Grounded | Correct | Note |
|---|---|---|---|---|
| q01 | Refused | yes | no | Chunks had no status_code/detail example. Code lives in docs_src. |
| q02 | Answered | yes | partial | No add_task call in the chunks. Claude said so. |
| q04 | Answered | yes | yes | Default value makes a query parameter optional. All claims trace to chunks. |
| q05 | Answered | yes | partial | Install step and UploadFile parameter, but no code. Claude said so. |
| q07 | Answered | yes | yes | Environment variables. Shallow but follows the chunks. |
| q10 | Refused | yes | no | Chunks only point to another page. |
| q11 | Answered | yes | yes | Use async def only if the library supports await, otherwise def. |
| q13 | Answered | yes | partial | Build command found, Dockerfile contents not retrieved. Claude said so. |

Result: 8/8 grounded and traceable to a chunk, 0 hallucinations. Fully correct 3/8, partial but honest 3/8, refused 2/8. If partial answers count as correct it is 6/8; counted strictly it is 3/8.

## Why answers are incomplete
- FastAPI markdown pages do not contain most of their code. They contain include lines such as {* ../../docs_src/handling_errors/tutorial001.py hl[1] *}. docs_src was never indexed, so the code examples are missing from every chunk (confirmed: handling-errors.md has 8 such lines and no code of its own).
- Short heading-led chunks win retrieval but carry little body text (same finding as E3).

## k=3 against k=5 on three hard questions (q12, q14, q15)

Price used: $2 per million input tokens, $10 per million output tokens (claude-sonnet-5-5). Output tokens include thinking.

| | k=3 | k=5 |
|---|---|---|
| q12 | Refused | Answered, grounded (root_path and --root-path found) |
| q14 | Partial, no "how to send the token" | Found the Authorization: Bearer header, but cut off at max_tokens 600 |
| q15 | Partial | About the same |
| Avg input tokens | 811 | 1,236 |
| Avg output tokens | 408 | 450 |
| Cost per question | $0.0057 | $0.0070 |

Reference: the eight-question run at k=3 cost $0.0040 per question on average (5,290 in, 2,160 out).
After the fix, q14 at k=5 and max_tokens 1500: complete answer, 1,158 in / 795 out, about $0.0103, stop_reason end_turn.

Decision: TOP_K = 5. It recovered q12 and found the header for q14, with about 22% higher cost per question. Only three questions, so 8.4 retests it properly.

## Things I got wrong or found along the way
- My first code replaced any answer containing the refusal sentence with the bare sentence, hiding partial answers. Now only an exact match counts as a refusal. A mixed answer is kept and flagged.
- Output tokens are much higher than the visible text (254 out for a 9-word refusal) because of a thinking block. Thinking varies run to run, so single-run output counts are noisy.
- A distance threshold cannot replace the prompt rule. The off-topic question "capital of France" had a closest distance of 0.834 and was refused for free. The near-topic "train a machine learning model inside FastAPI" had 0.299, better than many correct hits, and only the model's refusal stopped it.

## Ideas for 8.4 (pick one)
- Inline the docs_src code into the chunks that reference it. Strongest evidence so far.
- Merge very short chunks.



# Refusals and the distance threshold (R2, Mon 21 Dec)

12 questions in eval/refusal_questions.csv: 6 answerable, 3 off-topic, 3 plausible but absent (rate limiting, Redis caching, Stripe). Redis appears in the docs only in passing (websockets, docker, background-tasks), never explained as caching, so u5 is the hardest case.

Best distance per group (cosine, lower is closer):

| Group | Range |
|---|---|
| Answerable | 0.187 to 0.396 |
| Plausible but absent | 0.500 to 0.566 |
| Off-topic | 0.788 to 0.834 |

On these 12 a threshold anywhere between 0.396 and 0.500 separates answerable from unanswerable. I did not choose it. Answerable questions from the earlier checks were answered correctly at best distances up to 0.485 (q07 0.475, q13 0.474, q15 0.485), so a threshold near 0.45 would refuse real questions. Plausible-absent and hard answerable questions overlap between about 0.45 and 0.55.

Decision: keep MAX_DISTANCE = 0.6. The guard catches off-topic questions for free (no API call). The prompt rule catches the near-misses.

Result at 0.6: 6/6 answerable answered with a valid source, 6/6 unanswerable declined (3 by the distance guard, 3 by the model), no warnings.

Limits: 12 questions is small, three plausible-absent questions is the minimum, and the answerable questions were direct topics. The 8.4 evaluation uses fresh questions and tests this properly.

