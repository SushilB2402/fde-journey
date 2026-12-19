"""Shared settings. No secrets here: the API key comes from the ANTHROPIC_API_KEY environment variable."""

# Cheap model for bulk work such as the 20-document extraction run.
MODEL_CHEAP = "claude-haiku-5-5"

# Stronger model for answering questions in the RAG assistant.
MODEL_ANSWER = "claude-sonnet-5-5"
