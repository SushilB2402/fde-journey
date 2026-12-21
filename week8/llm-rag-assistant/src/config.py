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
TOP_K = 5  # chosen in R1: k=5 answered q12 and found the header for q14 that k=3 missed

# RAG answering settings (R1).
# Chunks further away than this are not sent to Claude. 0.6 is a starting guess;
# R2 tunes it with off-topic questions.
MAX_DISTANCE = 0.6
# The plan said 600, but thinking tokens count towards this cap and cut q14 off mid-sentence.
MAX_TOKENS = 1500

# The one sentence the app says when the docs do not answer the question.
REFUSAL = "I do not know based on the documentation."
