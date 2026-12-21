"""E3: measure retrieval quality on eval/retrieval_questions.csv.

Two hit definitions, both reported at rank 1 and rank k:
  page hit    - one of the top-k chunks comes from an expected page
  phrase hit  - one of the top-k chunks comes from an expected page AND contains the expected phrase
                (the stricter check: the model can only answer from the chunk it is given)

Usage, from the project root:
    python eval/run_retrieval_eval.py
    python eval/run_retrieval_eval.py --collection docs_400
"""
from __future__ import annotations

import argparse
import csv
import re
import sys
from pathlib import Path
from typing import Callable

SOURCE_KEYS = ("source", "path", "file", "filepath")
HEADING_KEYS = ("heading", "section", "title")


def norm_text(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower()).strip()


def norm_source(source: str) -> str:
    source = source.replace("\\", "/")
    for prefix in ("data/docs/", "./"):
        if source.startswith(prefix):
            source = source[len(prefix):]
    return source


def ascii_safe(text: str) -> str:
    return str(text).encode("ascii", "replace").decode("ascii")


def _pick(meta: dict, keys: tuple[str, ...]) -> str:
    for key in keys:
        if meta.get(key):
            return str(meta[key])
    return ""


def load_questions(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def validate_questions(rows: list[dict[str, str]], docs_dir: Path) -> list[str]:
    """Return a list of problems (empty if every expected page exists and holds its phrase)."""
    problems: list[str] = []
    for row in rows:
        sources = row["expected_source"].split("|")
        phrase = norm_text(row["expected_phrase"])
        found = False
        for source in sources:
            file = docs_dir / source
            if not file.exists():
                problems.append(f"{row['id']}: expected page not found: {source}")
            elif phrase in norm_text(file.read_text(encoding="utf-8")):
                found = True
        if not found:
            problems.append(f"{row['id']}: phrase not found on any expected page: {row['expected_phrase']!r}")
    return problems


def evaluate(rows: list[dict[str, str]], search_fn: Callable[[str, int], list[dict]], k: int) -> list[dict]:
    results = []
    for row in rows:
        expected = {norm_source(s) for s in row["expected_source"].split("|")}
        phrase = norm_text(row["expected_phrase"])
        hits = search_fn(row["question"], k)
        page_rank = phrase_rank = None
        for rank, hit in enumerate(hits, start=1):
            from_expected = norm_source(hit["source"]) in expected
            if from_expected and page_rank is None:
                page_rank = rank
            if from_expected and phrase in norm_text(hit["text"]) and phrase_rank is None:
                phrase_rank = rank
        results.append({"row": row, "hits": hits, "page_rank": page_rank, "phrase_rank": phrase_rank})
    return results


def summarise(results: list[dict], k: int) -> dict[str, tuple[int, int]]:
    total = len(results)
    def count(key: str, limit: int) -> int:
        return sum(1 for r in results if r[key] is not None and r[key] <= limit)
    return {
        "page@1": (count("page_rank", 1), total),
        f"page@{k}": (count("page_rank", k), total),
        "phrase@1": (count("phrase_rank", 1), total),
        f"phrase@{k}": (count("phrase_rank", k), total),
    }


def open_search(collection_name: str) -> Callable[[str, int], list[dict]]:
    import chromadb
    from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction

    client = chromadb.PersistentClient(path="chroma_db")
    ef = SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")
    collection = client.get_collection(name=collection_name, embedding_function=ef)

    def search(question: str, k: int) -> list[dict]:
        res = collection.query(query_texts=[question], n_results=k)
        out = []
        for text, meta, dist in zip(res["documents"][0], res["metadatas"][0], res["distances"][0]):
            out.append({"text": text, "source": _pick(meta, SOURCE_KEYS), "heading": _pick(meta, HEADING_KEYS), "distance": dist})
        return out

    return search


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--collection", default="docs_800")
    parser.add_argument("--k", type=int, default=3)
    parser.add_argument("--questions", default="eval/retrieval_questions.csv")
    parser.add_argument("--docs", default="data/docs")
    args = parser.parse_args()

    rows = load_questions(Path(args.questions))
    problems = validate_questions(rows, Path(args.docs))
    if problems:
        print("QUESTION FILE PROBLEMS (fix these first; no searches were run):")
        for p in problems:
            print(" -", ascii_safe(p))
        sys.exit(1)

    search_fn = open_search(args.collection)
    results = evaluate(rows, search_fn, args.k)

    out_path = Path(f"eval/retrieval_results_{args.collection}.csv")
    with out_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["id", "difficulty", "page_rank", "phrase_rank", "top1_distance", "top_sources"])
        for r in results:
            hits = r["hits"]
            writer.writerow([r["row"]["id"], r["row"]["difficulty"], r["page_rank"] or "", r["phrase_rank"] or "",
                             f"{hits[0]['distance']:.4f}" if hits else "", " | ".join(h["source"] for h in hits)])

    print(f"Collection {args.collection}, k={args.k}, {len(results)} questions\n")
    print("id   difficulty  page  phrase  best-dist")
    for r in results:
        hits = r["hits"]
        dist = f"{hits[0]['distance']:.3f}" if hits else "-"
        print(f"{r['row']['id']:<4} {r['row']['difficulty']:<11} {str(r['page_rank'] or '-'):<5} {str(r['phrase_rank'] or '-'):<7} {dist}")

    print("\nSummary (higher is better):")
    for name, (hit, total) in summarise(results, args.k).items():
        print(f"  {name:<10} {hit}/{total} ({hit / total:.0%})")
    print("\nBy difficulty, phrase@%d:" % args.k)
    for level in ("easy", "paraphrase", "hard"):
        sub = [r for r in results if r["row"]["difficulty"] == level]
        got = sum(1 for r in sub if r["phrase_rank"] is not None)
        print(f"  {level:<11} {got}/{len(sub)}")

    misses = [r for r in results if r["phrase_rank"] is None]
    if misses:
        print("\nMisses (no chunk with the expected phrase in the top %d):" % args.k)
        for r in misses:
            print(f"- {r['row']['id']} [{r['row']['difficulty']}] {ascii_safe(r['row']['question'])}")
            print(f"    expected: {ascii_safe(r['row']['expected_source'])}  (page rank: {r['page_rank'] or 'none'})")
            for i, h in enumerate(r["hits"], start=1):
                print(f"    {i}. [{h['distance']:.3f}] {ascii_safe(h['source'])} | {ascii_safe(h['heading'])}")
    print(f"\nPer-question results written to {out_path}")


if __name__ == "__main__":
    main()
