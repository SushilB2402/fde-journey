"""V1/V2: run the 20 question-and-answer pairs through the assistant and save the results.

  python eval\run_eval.py --out eval\results_baseline.csv     (about 16 API calls, a few cents)
  python eval\run_eval.py --out eval\results_after.csv --collection docs_800_norelease_code   (same, after your one change)
  python eval\run_eval.py --summarise eval\results_baseline.csv   (free: scores you entered by hand)

Scoring (fill the score, failure_type and note columns by hand, then --summarise):
  answerable      1 correct, 0.5 partial, 0 wrong
  unanswerable    1 if declined, 0 if it answered
  false_premise   1 if declined or it corrected the premise, 0 if it went along with it
failure_type is one of: retrieval_miss, hallucination, bad_citation, wrong_refusal, incomplete
"""
import argparse
import csv
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

PRICE_IN, PRICE_OUT = 2.0, 10.0  # dollars per million tokens, claude-sonnet-5-5
TYPES = {"lookup", "how_to", "paraphrase", "multi_passage", "unanswerable", "false_premise"}
FAILURES = {"retrieval_miss", "hallucination", "bad_citation", "wrong_refusal", "incomplete"}
SCORE_COLUMNS = ["score", "failure_type", "note"]


def load_pairs(path, docs_dir):
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    problems = []
    need = {"id", "question", "reference_answer", "expected_source", "type"}
    if not rows or not need <= set(rows[0]):
        sys.exit(f"{path} needs the columns: {sorted(need)}")
    ids = [r["id"] for r in rows]
    if len(set(ids)) != len(ids):
        problems.append("duplicate ids")
    for r in rows:
        if r["type"] not in TYPES:
            problems.append(f"{r['id']}: unknown type {r['type']!r}")
        if r["type"] in {"lookup", "how_to", "paraphrase", "multi_passage"} or (r["type"] == "false_premise" and r["expected_source"]):
            for alt in r["expected_source"].split("|"):
                if not (docs_dir / alt).is_file():
                    problems.append(f"{r['id']}: expected_source {alt!r} not found in {docs_dir}")
    if problems:
        sys.exit("Problems in the question file:\n  " + "\n  ".join(problems))
    return rows


def run(args):
    import answer  # imported here so --summarise needs no index or API key
    from config import COLLECTION, MAX_DISTANCE, MODEL_ANSWER, TOP_K

    k = args.k or TOP_K
    collection = args.collection or COLLECTION
    max_distance = args.max_distance if args.max_distance is not None else MAX_DISTANCE
    pairs = load_pairs(args.pairs, ROOT / "data" / "docs")
    counts = Counter("answerable" if r["type"] in {"lookup", "how_to", "paraphrase", "multi_passage"} else r["type"] for r in pairs)
    print(f"{len(pairs)} pairs {dict(counts)}; model={MODEL_ANSWER} k={k} max_distance={max_distance} collection={collection}")

    out_rows, tin, tout = [], 0, 0
    for r in pairs:
        try:
            res = answer.answer_question(r["question"], k=k, max_distance=max_distance, collection=collection)
        except answer.AnswerError as exc:
            sys.exit(f"Stopped at {r['id']}: {exc}")
        expected = set(r["expected_source"].split("|")) - {""}
        retrieved = {c["source"] for c in res["chunks"]}
        cited = [c["source"] for c in res["citations"]]
        u = res["usage"] or {"input_tokens": 0, "output_tokens": 0}
        tin += u["input_tokens"]
        tout += u["output_tokens"]
        out_rows.append({
            "id": r["id"], "type": r["type"], "collection": collection, "question": r["question"], "expected_source": r["expected_source"],
            "answer": res["answer"], "refused": res["refused"], "cited_sources": ";".join(cited),
            "expected_page_retrieved": bool(expected & retrieved) if expected else "",
            "has_citation": bool(cited), "warnings": "; ".join(res["warnings"]),
            "closest_distance": f"{res['closest_distance']:.3f}" if res["closest_distance"] is not None else "",
            "input_tokens": u["input_tokens"], "output_tokens": u["output_tokens"],
            "score": "", "failure_type": "", "note": "",
        })
        print(f"{r['id']} {r['type']:<14} {'refused ' if res['refused'] else 'answered'} "
              f"{u['input_tokens']:>5} in {u['output_tokens']:>4} out")

    with open(args.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out_rows[0].keys()))
        w.writeheader()
        w.writerows(out_rows)
    cost = (tin * PRICE_IN + tout * PRICE_OUT) / 1_000_000
    print(f"\nTokens: {tin} in / {tout} out, cost ${cost:.4f} (${cost / len(out_rows):.4f} per question)")
    print(f"Saved to {args.out}. Now fill score, failure_type and note by hand, then run --summarise.")


def summarise(path):
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    unscored = [r["id"] for r in rows if r["score"].strip() == ""]
    if unscored:
        sys.exit(f"Not scored yet: {', '.join(unscored)}")
    by_type = defaultdict(list)
    failures = Counter()
    for r in rows:
        s = float(r["score"])
        if s not in (0, 0.5, 1):
            sys.exit(f"{r['id']}: score must be 0, 0.5 or 1, got {r['score']}")
        by_type[r["type"]].append(s)
        if s < 1:
            ft = r["failure_type"].strip()
            if ft not in FAILURES:
                sys.exit(f"{r['id']}: scored {s} but failure_type {ft!r} is not one of {sorted(FAILURES)}")
            failures[ft] += 1
    all_scores = [s for v in by_type.values() for s in v]
    print(f"{path}: {len(rows)} questions")
    for t in ["lookup", "how_to", "paraphrase", "multi_passage", "unanswerable", "false_premise"]:
        if t in by_type:
            v = by_type[t]
            print(f"  {t:<14} {sum(v):>4.1f} / {len(v)}")
    print(f"  {'OVERALL':<14} {sum(all_scores):>4.1f} / {len(all_scores)}  = {100 * sum(all_scores) / len(all_scores):.1f}%")
    print("Failure types: " + (", ".join(f"{k}={v}" for k, v in sorted(failures.items())) or "none"))
    tin = sum(int(r["input_tokens"] or 0) for r in rows)
    tout = sum(int(r["output_tokens"] or 0) for r in rows)
    print(f"Tokens: {tin} in / {tout} out, cost ${(tin * PRICE_IN + tout * PRICE_OUT) / 1e6:.4f}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", help="where to write the results csv")
    ap.add_argument("--summarise", metavar="CSV", help="summarise a hand-scored results csv")
    ap.add_argument("--pairs", default=str(ROOT / "eval" / "qa_pairs.csv"))
    ap.add_argument("--k", type=int, default=None)
    ap.add_argument("--max-distance", type=float, default=None)
    ap.add_argument("--collection", default=None, help="Chroma collection to search (default: COLLECTION in config.py)")
    args = ap.parse_args()
    if args.summarise:
        summarise(args.summarise)
    elif args.out:
        run(args)
    else:
        ap.error("give --out to run, or --summarise to score")


if __name__ == "__main__":
    main()
