"""Search the Chroma index and return the hits as plain dicts.

Run directly:  python src\retrieve.py "How do I upload a file?"
"""
import sys
from pathlib import Path

import chromadb
from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction

from config import COLLECTION, TOP_K

# Same folder index_docs.py writes to, whatever directory you run from.
CHROMA_DIR = Path(__file__).resolve().parent.parent / "chroma_db"

_collections = {}  # name -> Chroma collection, so the embedding model loads once


def _get_collection(name):
    if name not in _collections:
        ef = SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")
        client = chromadb.PersistentClient(path=str(CHROMA_DIR))
        _collections[name] = client.get_collection(name=name, embedding_function=ef)
    return _collections[name]


def search(question, k=TOP_K, collection=COLLECTION):
    """Return up to k hits, closest first. Each hit is a dict:
    text, source, heading, chunk_index, distance (cosine, lower is closer)."""
    res = _get_collection(collection).query(
        query_texts=[question],
        n_results=k,
        include=["documents", "metadatas", "distances"],
    )
    hits = []
    for doc, meta, dist in zip(res["documents"][0], res["metadatas"][0], res["distances"][0]):
        meta = meta or {}
        hits.append(
            {
                "text": doc,
                "source": meta.get("source", ""),
                "heading": meta.get("heading", ""),
                "chunk_index": meta.get("chunk_index"),
                "distance": dist,
            }
        )
    return hits


if __name__ == "__main__":
    q = " ".join(sys.argv[1:]) or "How do I upload a file using UploadFile?"
    print(f"Q: {q}")
    for rank, hit in enumerate(search(q), start=1):
        snippet = hit["text"].replace("\n", " ")[:140]
        print(f"  {rank}. [{hit['distance']:.3f}] {hit['source']} | {hit['heading']} -> {snippet}")
