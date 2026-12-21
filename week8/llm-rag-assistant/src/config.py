"""Shared settings. No secrets here: the API key comes from the ANTHROPIC_API_KEY environment variable."""

# Cheap model for bulk work such as the 20-document extraction run.
MODEL_CHEAP = "claude-haiku-5-5"

# Stronger model for answering questions in the RAG assistant.
MODEL_ANSWER = "claude-sonnet-5-5"

# Retrieval settings chosen in E4 (see notes/retrieval_notes.md).
# Built with: python src/index_docs.py --collection docs_800_norelease --exclude release-notes.md
CHUNK_SIZE = 800
CHUNK_OVERLAP = 100
COLLECTION = "docs_800_norelease"
TOP_K = 3
