# Retrieval Notes

- Tune `CHUNK_SIZE` and `CHUNK_OVERLAP` together based on document density.
- Filter low-similarity chunks using `SIMILARITY_THRESHOLD`.

## E1: Chunking & Embeddings Baseline
- **Default settings:** `all-MiniLM-L6-v2` embeddings; markdown split by ATX headings first, then blank-line/fence-aware blocks up to ~800 chars with 100-char overlap.
- **Why:** Headings keep topic boundaries intact, fence-aware block splitting prevents mid-snippet cuts, and 800/100 balances enough context for RAG answers against diluted retrieval precision.
- **Sizes to compare in retrieval experiments:** `400`, `800`, and `1600` characters.
