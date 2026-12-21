# Retrieval Notes

- Tune `CHUNK_SIZE` and `CHUNK_OVERLAP` together based on document density.
- Filter low-similarity chunks using `SIMILARITY_THRESHOLD`.

## E1: Chunking & Embeddings Baseline
- **Default settings:** `all-MiniLM-L6-v2` embeddings; markdown split by ATX headings first, then blank-line/fence-aware blocks up to ~800 chars with 100-char overlap.
- **Why:** Headings keep topic boundaries intact, fence-aware block splitting prevents mid-snippet cuts, and 800/100 balances enough context for RAG answers against diluted retrieval precision.
- **Sizes to compare in retrieval experiments:** `400`, `800`, and `1600` characters.
- **Correction after testing:** the first chunker did not enforce the size limit (api_notes.md gave one 1,504-character chunk at size 800). Fixed: oversized blocks are split by line, overlap starts at a word boundary, and no chunk exceeds the limit (6 pytest tests). A code fence longer than the chunk size is now split by lines.

- **E2:** FastAPI docs (docs/en/docs, 159 markdown files, 1.5 MB) indexed into Chroma collection docs_800 (cosine, all-MiniLM-L6-v2, 800/100): 3085 chunks. Five spot checks: 4 of 5 returned the right page in the top 3; the TestClient question missed tutorial/testing.md and returned release-notes.md and testing-websockets.md instead.

- **E2 observations:** release-notes.md is noisy for API-name queries (candidate to exclude in E4). A page-level hit can hide the wrong chunk (the CORS question returned the More info chunk of tutorial/cors.md, not the one with the usage), so E3 scores both the page and an expected phrase. Top distances were 0.11 to 0.37 for the four good matches and about 0.51 for the TestClient miss, a first guide for the R2 threshold.
## E3: baseline (collection docs_800, k=3, 15 questions)
- Results: page@1 11/15 (73%), page@3 12/15 (80%), phrase@1 3/15 (20%), phrase@3 5/15 (33%).
- By difficulty, phrase@3: easy 2/5, paraphrase 1/5, hard 2/5.
- Reading: page@3 says the right page is usually found; phrase@3 says the chunk that holds the answer often is not. For the assistant the chunk is what counts, so E4 aims at phrase@3.
- Suspected causes for the 10 phrase misses (from the printed top 3; to confirm by reading the chunks):
  - q01, q12, q15: right page at rank 1, but the top chunks are short heading-led sections (for example Recap) that match the query words; the chunk with the answer ranks lower.
  - q10, q13: right page and plausibly useful chunks (Changing the default, Build the Docker Image) but the expected phrase is in a neighbouring chunk, so the phrase check may be stricter than needed.
  - q04, q08: related pages compete (query-params-str-validations Default values; response-model Return the same input data). Possible alternative valid answers.
  - q03: release-notes.md and testing-websockets.md outrank tutorial/testing.md (release notes mention TestClient many times).
  - q06: no lifespan page in the top 3; vocabulary mismatch (starts and stops versus lifespan).
  - q09: all best distances above 0.62; vocabulary mismatch (share logic versus dependencies).
- Distances: phrase hits had best distances 0.25 to 0.48; misses 0.36 to 0.63. The ranges overlap, so a distance threshold alone will not separate answerable from unanswerable questions (to test in R2 with real unanswerable questions).
- E4 plan: compare 400, 800 and 1600 characters on phrase@3 and page@3. Candidates afterwards, one at a time: exclude release-notes.md, merge short chunks into their neighbour, add the heading to the chunk text.


## E4: chunk size and release-notes experiment (Mon 21 Dec)

Same 15 questions, k=3, same embedding model (all-MiniLM-L6-v2). Only the index changed, one thing at a time.

| Collection | Chunk size | Chunks | page@1 | page@3 | phrase@1 | phrase@3 |
|---|---|---|---|---|---|---|
| docs_400 | 400 | 5,256 | 10/15 | 13/15 | 1/15 | 2/15 |
| docs_800 (baseline) | 800 | 3,085 | 11/15 | 12/15 | 3/15 | 5/15 |
| docs_1600 | 1600 | 2,332 | 10/15 | 11/15 | 3/15 | 3/15 |
| docs_800_norelease | 800, release-notes.md excluded | 1,627 | 11/15 | 13/15 | 3/15 | 6/15 |

### What I saw
- 400 finds the right page slightly more often (page@3 13/15) but returns heading-led chunks with too little body, so phrase@3 drops to 2/15.
- 1600 is worse on page hits. MiniLM only embeds about the first 256 tokens (about 1000 characters), so the back of a 1600-character chunk does not affect retrieval.
- release-notes.md was 1,458 of 3,085 chunks (47%) and showed up as noise in q01, q03, q05. Excluding it gave the best result and halved the index. The gain is one question in 15, so it is modest, but the reason is sound.
- Several phrase misses are on the right page (q01, q10, q12, q13, q15). The phrase check is probably too strict there, so phrase@3 understates real quality.
- Real misses are vocabulary mismatch: q06 (lifespan) and q09 (dependencies) never return the expected page.

### Decision
Use docs_800_norelease: chunk size 800, overlap 100, release-notes.md excluded.

### Not tried yet
- Merging very short chunks (heading plus one line).
- Putting the heading text inside the chunk text (--heading-in-text).
- Distance threshold: phrase hits sit at 0.25 to 0.52 and misses overlap, so a threshold alone will not separate them. Test in R2.

