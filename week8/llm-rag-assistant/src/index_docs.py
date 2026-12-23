"""Index the documentation set into a Chroma collection.

Usage, from the project root (each collection is one experiment, so use a new name for each):
    python src/index_docs.py --chunk-size 400
    python src/index_docs.py --chunk-size 1600
    python src/index_docs.py --chunk-size 800 --collection docs_800_norelease --exclude release-notes.md
    python src/index_docs.py --chunk-size 800 --collection docs_800_heading --heading-in-text
    python src/index_docs.py --collection docs_800_norelease_code --exclude release-notes.md --inline-code ..\\fastapi-docs-src\\docs_src

Defaults reproduce the original docs_800 build. A collection that already holds chunks is never
modified unless you pass --rebuild, because upsert alone would leave stale chunks behind.
"""
from __future__ import annotations

import argparse
import re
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


# The FastAPI markdown pages do not contain most of their code. They contain lines such as
#   {* ../../docs_src/handling_errors/tutorial001.py hl[1] *}
# and the code lives in the repository's docs_src folder. These paths are relative to docs/en, so
# "../../docs_src/" means "the docs_src folder at the repository root".
INCLUDE_LINE = re.compile(r"^\{\*\s+(\S+)([^\n]*?)\*\}[ \t]*$", re.MULTILINE)
DOCS_SRC_PREFIX = "../../docs_src/"
TITLE = re.compile(r'title\["([^"]+)"\]')
HIGHLIGHT = re.compile(r"hl\[([^\]]*)\]")


def highlighted_lines(code, hl):
    """Pick the lines named in hl[...], for example "3,6:8", with a gap marker between separate blocks."""
    wanted = set()
    for part in hl.split(","):
        part = part.strip()
        if ":" in part:
            a, b = part.split(":", 1)
            if a.strip().isdigit() and b.strip().isdigit():
                wanted.update(range(int(a), int(b) + 1))
        elif part.isdigit():
            wanted.add(int(part))
    lines = code.splitlines()
    picked, previous = [], None
    for number in sorted(n for n in wanted if 1 <= n <= len(lines)):
        if previous is not None and number != previous + 1:
            picked.append("# ...")
        picked.append(lines[number - 1])
        previous = number
    return "\n".join(picked)


def inline_code(text, docs_src, stats):
    """Replace each include line with the code it points to, in a fenced block.

    A page often points at the same file many times, once per section, with different lines
    highlighted. Inlining the whole file every time floods the index with near-identical chunks,
    so the whole file is inlined the first time it appears on a page and only the highlighted
    lines (hl[...]) after that. A line that points somewhere else, or at a missing file, is left
    exactly as it was."""
    seen = set()

    def replace(match):
        path, rest = match.group(1), match.group(2)
        if not path.startswith(DOCS_SRC_PREFIX):
            stats["left_alone"] += 1
            return match.group(0)
        rel = path[len(DOCS_SRC_PREFIX):]
        file = docs_src / rel
        if not file.is_file():
            stats["missing"] += 1
            return match.group(0)
        code = file.read_text(encoding="utf-8", errors="replace").rstrip()
        title = TITLE.search(rest)
        label = title.group(1) if title else rel
        lang = file.suffix.lstrip(".") or "text"
        hl = HIGHLIGHT.search(rest)
        if rel in seen:
            stats["repeats"] += 1
            part = highlighted_lines(code, hl.group(1)) if hl else ""
            if not part:
                return f"Example code ({label}): same file as shown earlier on this page."
            stats["code_chars"] += len(part)
            return f"Example code ({label}), the lines this section is about:\n\n```{lang}\n{part}\n```"
        seen.add(rel)
        stats["inlined"] += 1
        stats["code_chars"] += len(code)
        return f"Example code ({label}):\n\n```{lang}\n{code}\n```"

    return INCLUDE_LINE.sub(replace, text)


def build_records(md_files, docs_dir, chunk_size, overlap, exclude, heading_in_text, docs_src=None, stats=None):
    ids, documents, metadatas = [], [], []
    stats = stats if stats is not None else {}
    for key in ("inlined", "repeats", "missing", "left_alone", "code_chars"):
        stats.setdefault(key, 0)
    for path in md_files:
        rel_source = path.relative_to(docs_dir).as_posix()
        if rel_source in exclude:
            continue
        raw_text = path.read_text(encoding="utf-8", errors="replace")
        if docs_src is not None:
            raw_text = inline_code(raw_text, docs_src, stats)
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
    parser.add_argument("--inline-code", metavar="DOCS_SRC", default=None,
                        help="path to the docs_src folder of the FastAPI repository; include lines are replaced by the code")
    parser.add_argument("--rebuild", action="store_true", help="delete the collection first if it exists")
    args = parser.parse_args()

    overlap = args.overlap if args.overlap is not None else args.chunk_size // 8
    name = args.collection or f"docs_{args.chunk_size}"

    docs_src = Path(args.inline_code) if args.inline_code else None
    if docs_src is not None and not docs_src.is_dir():
        raise SystemExit(f"--inline-code folder not found: {docs_src}")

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

    stats = {}
    ids, documents, metadatas = build_records(
        md_files, DOCS_DIR, args.chunk_size, overlap, set(args.exclude), args.heading_in_text, docs_src, stats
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
    if docs_src is not None:
        print(f"Code inlined: {stats['inlined']} files in full, {stats['repeats']} repeat references as highlighted "
              f"lines ({stats['code_chars']} characters), {stats['missing']} missing files, "
              f"{stats['left_alone']} lines left alone")
    print(f"Indexed/upserted {total} chunks. Collection count: {collection.count()}")


if __name__ == "__main__":
    main()
