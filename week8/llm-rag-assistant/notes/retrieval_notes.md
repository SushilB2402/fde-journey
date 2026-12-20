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