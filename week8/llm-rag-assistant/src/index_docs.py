from pathlib import Path
import chromadb
from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction

# Adjust import if chunking.py lives under src/ or a package
from chunking import chunk_markdown_text

DOCS_DIR = Path("data/docs")
CHROMA_DIR = Path("chroma_db")
COLLECTION_NAME = "docs_800"
BATCH_SIZE = 64


def batched(items, size):
    for i in range(0, len(items), size):
        yield items[i : i + size]


def extract_chunk_fields(chunk):
    if isinstance(chunk, str):
        return chunk, ""
    if isinstance(chunk, dict):
        return chunk.get("text", ""), chunk.get("heading", "")
    return getattr(chunk, "text", ""), getattr(chunk, "heading", "")


def main():
    md_files = sorted(DOCS_DIR.rglob("*.md"))
    if not md_files:
        raise RuntimeError(f"No .md files found under {DOCS_DIR}")

    ef = SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    collection = client.get_or_create_collection(
        name=COLLECTION_NAME,
        embedding_function=ef,
        metadata={"hnsw:space": "cosine"},
    )

    ids, documents, metadatas = [], [], []

    for path in md_files:
        rel_source = path.relative_to(DOCS_DIR).as_posix()
        raw_text = path.read_text(encoding="utf-8", errors="replace")
        chunks = chunk_markdown_text(raw_text, source=rel_source)

        for idx, chunk in enumerate(chunks):
            text, heading = extract_chunk_fields(chunk)
            text = text.strip()
            if not text:
                continue
            chunk_id = f"{rel_source}::chunk_{idx}"
            ids.append(chunk_id)
            documents.append(text)
            metadatas.append({
                "source": rel_source,
                "heading": heading,
                "chunk_index": idx,
            })

    total = len(ids)
    for batch_ids, batch_docs, batch_meta in zip(
        batched(ids, BATCH_SIZE),
        batched(documents, BATCH_SIZE),
        batched(metadatas, BATCH_SIZE),
    ):
        collection.upsert(ids=batch_ids, documents=batch_docs, metadatas=batch_meta)

    print(f"Indexed/upserted {total} chunks. Collection count: {collection.count()}")


if __name__ == "__main__":
    main()