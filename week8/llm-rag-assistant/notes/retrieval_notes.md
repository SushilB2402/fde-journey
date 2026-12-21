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
