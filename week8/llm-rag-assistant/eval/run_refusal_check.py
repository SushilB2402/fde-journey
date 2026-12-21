"""R2: calibrate the distance threshold and check that answerable questions get cited answers
and unanswerable ones are declined.

  python eval\run_refusal_check.py --dry                 (free: prints best distances only, no API calls)
  python eval\run_refusal_check.py                       (12 API calls at most; writes eval\refusal_check.csv)
  python eval\run_refusal_check.py --max-distance 0.55   (try another threshold)
"""
import argparse
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import answer  # noqa: E402
from config import MAX_DISTANCE, TOP_K  # noqa: E402


def load(path):
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        sys.exit(f"No questions in {path}")
    return rows


def best_distance(question):
    hits = answer.search(question, k=TOP_K)
    return hits[0]["distance"] if hits else None


def dry_run(rows):
    print(f"{'id':<4} {'kind':<17} {'best-dist':>9}  question")
    dists = {"answerable": [], "unanswerable": []}
    for r in sorted(rows, key=lambda r: best_distance(r["question"])):
        d = best_distance(r["question"])
        group = "answerable" if r["kind"] == "answerable" else "unanswerable"
        dists[group].append(d)
        print(f"{r['id']:<4} {r['kind']:<17} {d:9.3f}  {r['question'][:70]}")
    worst_ok, best_bad = max(dists["answerable"]), min(dists["unanswerable"])
    print(f"\nFurthest answerable question: {worst_ok:.3f}")
    print(f"Closest unanswerable question: {best_bad:.3f}")
    if worst_ok < best_bad:
        print(f"A threshold between {worst_ok:.3f} and {best_bad:.3f} separates them.")
    else:
        print("No threshold separates them: unanswerable questions overlap answerable ones.")
        print("The prompt's refusal rule has to catch those. Keep the threshold loose.")
    print(f"Current MAX_DISTANCE: {MAX_DISTANCE}")


def full_run(rows, max_distance, out):
    results = []
    for r in rows:
        res = answer.answer_question(r["question"], max_distance=max_distance)
        answerable = r["kind"] == "answerable"
        if answerable:
            ok = (not res["refused"]) and bool(res["citations"]) and not res["warnings"]
        else:
            ok = res["refused"]
        how = ""
        if res["refused"]:
            how = "distance guard" if res["reason"].startswith("no chunk") else "model"
        cited = ",".join(c["source"] for c in res["citations"])
        expected_hit = bool(answerable and r["expected_source"] in cited)
        results.append({
            "id": r["id"], "kind": r["kind"], "pass": ok, "refused": res["refused"], "refused_by": how,
            "closest_distance": f"{res['closest_distance']:.3f}" if res["closest_distance"] is not None else "",
            "warnings": "; ".join(res["warnings"]), "cited_expected_page": expected_hit,
            "answer_start": res["answer"][:80].replace("\n", " "),
        })
        print(f"{r['id']:<4} {r['kind']:<17} {'PASS' if ok else 'FAIL'}  "
              f"refused={res['refused']!s:<5} {how:<14} dist={results[-1]['closest_distance']}")
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(results[0].keys()))
        w.writeheader()
        w.writerows(results)
    a = [x for x in results if x["kind"] == "answerable"]
    u = [x for x in results if x["kind"] != "answerable"]
    print(f"\nanswerable answered with a valid source: {sum(x['pass'] for x in a)}/{len(a)}")
    print(f"unanswerable declined: {sum(x['pass'] for x in u)}/{len(u)}")
    print(f"max_distance used: {max_distance}; results in {out}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--max-distance", type=float, default=MAX_DISTANCE)
    ap.add_argument("--questions", default=str(ROOT / "eval" / "refusal_questions.csv"))
    ap.add_argument("--out", default=str(ROOT / "eval" / "refusal_check.csv"))
    args = ap.parse_args()
    rows = load(args.questions)
    if args.dry:
        dry_run(rows)
    else:
        full_run(rows, args.max_distance, args.out)


if __name__ == "__main__":
    main()
