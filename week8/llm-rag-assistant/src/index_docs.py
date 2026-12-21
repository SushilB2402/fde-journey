"""Index the documentation set into a Chroma collection.

Usage, from the project root (each collection is one experiment, so use a new name for each):
    python src/index_docs.py --chunk-size 400
    python src/index_docs.py --chunk-size 1600
    python src/index_docs.py --chunk-size 800 --collection docs_800_norelease --exclude release-notes.md
    python src/index_docs.py --chunk-size 800 --collection docs_800_heading --heading-in-text

Defaults reproduce the original docs_800 build. A collection that already holds chunks is never
modified unless you pass --rebuild, because upsert alone would leave stale chunks behind.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import chromadb
from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction

# Adjust import if chunking.py lives under src/ or a package
from chunking import chunk_markdown_text

DOCS_DIR = Path("data/docs")
CHROMA_DIR = Path("chroma_db")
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


def build_records(md_files, docs_dir, chunk_size, overlap, exclude, heading_in_text):
    ids, documents, metadatas = [], [], []
    for path in md_files:
        rel_source = path.relative_to(docs_dir).as_posix()
        if rel_source in exclude:
            continue
        raw_text = path.read_text(encoding="utf-8", errors="replace")
        chunks = chunk_markdown_text(raw_text, source=rel_source, chunk_size=chunk_size, overlap=overlap)

        for idx, chunk in enumerate(chunks):
            text, heading = extract_chunk_fields(chunk)
            text = text.strip()
            if not text:
                continue
            ids.append(f"{rel_source}::chunk_{idx}")
            # Optional experiment: embed the heading together with the text.
            documents.append(f"{heading}\n\n{text}" if heading_in_text and heading else text)
            metadatas.append({"source": rel_source, "heading": heading, "chunk_index": idx})
    return ids, documents, metadatas


def main():
    parser = argparse.ArgumentParser(description="Index docs into Chroma.")
    parser.add_argument("--chunk-size", type=int, default=800)
    parser.add_argument("--overlap", type=int, default=None,
                        help="default: one eighth of the chunk size (100 for 800), so the ratio stays constant")
    parser.add_argument("--collection", default=None, help="default: docs_<chunk-size>")
    parser.add_argument("--exclude", nargs="*", default=[], help="pages to leave out, relative to data/docs")
    parser.add_argument("--heading-in-text", action="store_true", help="prepend the heading to each chunk's text")
    parser.add_argument("--rebuild", action="store_true", help="delete the collection first if it exists")
    args = parser.parse_args()

    overlap = args.overlap if args.overlap is not None else args.chunk_size // 8
    name = args.collection or f"docs_{args.chunk_size}"

    md_files = sorted(DOCS_DIR.rglob("*.md"))
    if not md_files:
        raise RuntimeError(f"No .md files found under {DOCS_DIR}")

    ef = SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    if args.rebuild:
        try:
            client.delete_collection(name)
        except Exception:
            pass  # nothing to delete
    collection = client.get_or_create_collection(
        name=name,
        embedding_function=ef,
        metadata={"hnsw:space": "cosine"},
    )
    existing = collection.count()
    if existing:
        raise SystemExit(
            f"Collection {name} already holds {existing} chunks. Use a new --collection name, "
            f"or pass --rebuild to delete and recreate it."
        )

    ids, documents, metadatas = build_records(
        md_files, DOCS_DIR, args.chunk_size, overlap, set(args.exclude), args.heading_in_text
    )

    total = len(ids)
    for batch_ids, batch_docs, batch_meta in zip(
        batched(ids, BATCH_SIZE),
        batched(documents, BATCH_SIZE),
        batched(metadatas, BATCH_SIZE),
    ):
        collection.upsert(ids=batch_ids, documents=batch_docs, metadatas=batch_meta)

    print(f"Collection {name}: chunk size {args.chunk_size}, overlap {overlap}, "
          f"excluded {sorted(args.exclude) or 'nothing'}, heading in text {args.heading_in_text}")
    print(f"Indexed/upserted {total} chunks. Collection count: {collection.count()}")


if __name__ == "__main__":
    main()
