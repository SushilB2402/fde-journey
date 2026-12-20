from pathlib import Path
import chromadb
from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction

CHROMA_DIR = Path("chroma_db")
COLLECTION_NAME = "docs_800"


def search(question: str, k: int = 3):
    ef = SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    collection = client.get_collection(name=COLLECTION_NAME, embedding_function=ef)

    res = collection.query(
        query_texts=[question],
        n_results=k,
        include=["documents", "metadatas", "distances"],
    )

    docs = res["documents"][0]
    metas = res["metadatas"][0]
    dists = res["distances"][0]

    return [
        {
            "text": doc,
            "source": meta.get("source", ""),
            "heading": meta.get("heading", ""),
            "distance": dist,
        }
        for doc, meta, dist in zip(docs, metas, dists)
    ]


if __name__ == "__main__":
    questions = [
        "How do I define path parameters and type validation?",
        "How does OAuth2 with password and bearer tokens work?",
        "How do I handle background tasks?",
        "How do I write unit tests with TestClient?",
        "How do I configure CORS middleware?",
    ]
    for q in questions:
        print(f"\nQ: {q}")
        for rank, hit in enumerate(search(q, k=3), start=1):
            snippet = hit["text"].replace("\n", " ")[:140]
            print(
                f"  {rank}. [{hit['distance']:.4f}] {hit['source']} "
                f"| {hit['heading']} -> {snippet}"
            )