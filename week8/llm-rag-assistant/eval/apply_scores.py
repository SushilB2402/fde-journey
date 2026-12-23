"""Merge hand-entered scores into a results file.

  python eval\apply_scores.py eval\results_baseline.csv eval\baseline_scores.csv

The scores file has the columns id, score, failure_type, note and one row per question.
Edit it in any text editor. Excel is not needed, and the long answers in the results file are never touched.
"""
import csv
import sys
from pathlib import Path


def main():
    if len(sys.argv) != 3:
        sys.exit("Usage: python eval\\apply_scores.py <results.csv> <scores.csv>")
    results_path, scores_path = Path(sys.argv[1]), Path(sys.argv[2])
    with open(scores_path, newline="", encoding="utf-8-sig") as f:
        scores = {r["id"].strip(): r for r in csv.DictReader(f)}
    with open(results_path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        fields = reader.fieldnames
        rows = list(reader)
    missing = [r["id"] for r in rows if r["id"] not in scores]
    extra = [i for i in scores if i not in {r["id"] for r in rows}]
    if missing or extra:
        sys.exit(f"Ids missing from the scores file: {missing}; ids not in the results: {extra}")
    for r in rows:
        s = scores[r["id"]]
        r["score"], r["failure_type"], r["note"] = s["score"].strip(), s["failure_type"].strip(), s["note"].strip()
    try:
        with open(results_path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerows(rows)
    except PermissionError:
        sys.exit(f"Cannot write {results_path}. Close it in Excel (or any other program) and run this again.")
    print(f"Wrote {len(rows)} scores into {results_path}")


if __name__ == "__main__":
    main()
