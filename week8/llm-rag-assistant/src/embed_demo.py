from __future__ import annotations

import numpy as np
from sentence_transformers import SentenceTransformer

MODEL_NAME = "all-MiniLM-L6-v2"

SENTENCES = [
    "Vector databases store embeddings for semantic search.",
    "Semantic retrieval uses dense vector representations to find similar text.",
    "Chunking long markdown files by heading preserves section context.",
    "Splitting documents at section headers keeps related paragraphs together.",
    "Baking sourdough bread requires flour, water, salt, and time.",
    "Exchange rates fluctuate daily across global currency markets.",
]


def main() -> None:
    model = SentenceTransformer(MODEL_NAME)
    embeddings = model.encode(SENTENCES, normalize_embeddings=True)

    # Because embeddings are L2-normalized, dot product == cosine similarity
    sim_matrix = embeddings @ embeddings.T

    print(f"Model: {MODEL_NAME} | shape: {embeddings.shape}\n")
    header = "Idx | " + " ".join(f"S{i}   " for i in range(len(SENTENCES)))
    print(header)
    print("-" * len(header))
    for i, row in enumerate(sim_matrix):
        vals = " ".join(f"{v:5.2f}" for v in row)
        print(f"S{i}  | {vals}")

    paraphrase_score = float(sim_matrix[0, 1])
    unrelated_score = float(sim_matrix[0, 4])
    print(f"\nCheck S0-S1 (paraphrase): {paraphrase_score:.3f}")
    print(f"Check S0-S4 (unrelated):  {unrelated_score:.3f}")
    assert paraphrase_score > unrelated_score, "Expected paraphrase to outscore unrelated sentence"


if __name__ == "__main__":
    main()