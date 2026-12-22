"""Run questions through the RAG pipeline and write one report to read and mark by hand.

Examples:
  python eval\\run_rag_check.py --ids q01,q02,q04,q05,q07,q10,q11,q13 --k 3 --out eval\\rag_check_k3.md
  python eval\\run_rag_check.py --ids q12,q14,q15 --k 5 --out eval\\rag_check_hard_k5.md --price-in 3 --price-out 15

--price-in / --price-out are dollars per million tokens. Copy them from the Anthropic pricing
page for the answer model; nothing is assumed here.
"""
import argparse
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from answer import answer_question  # noqa: E402
from config import MAX_DISTANCE  # noqa: E402


def load_questions(path, ids):
    with open(path, newline="", encoding="utf-8") as f:
        rows = {r["id"]: r for r in csv.DictReader(f)}
    missing = [i for i in ids if i not in rows]
    if missing:
        sys.exit(f"Unknown question ids: {missing}")
    return [rows[i] for i in ids]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ids", required=True, help="comma-separated, e.g. q01,q02")
    ap.add_argument("--k", type=int, default=3)
    ap.add_argument("--max-distance", type=float, default=MAX_DISTANCE)
    ap.add_argument("--questions", default=str(ROOT / "eval" / "retrieval_questions.csv"))
    ap.add_argument("--out", required=True)
    ap.add_argument("--price-in", type=float, default=None, help="$ per million input tokens")
    ap.add_argument("--price-out", type=float, default=None, help="$ per million output tokens")
    args = ap.parse_args()

    ids = [i.strip() for i in args.ids.split(",") if i.strip()]
    questions = load_questions(args.questions, ids)
    have_prices = args.price_in is not None and args.price_out is not None

    lines = [f"# RAG check: k={args.k}, max_distance={args.max_distance}", ""]
    total_in = total_out = 0
    total_cost = 0.0
    for row in questions:
        res = answer_question(row["question"], k=args.k, max_distance=args.max_distance)
        u = res["usage"] or {"input_tokens": 0, "output_tokens": 0}
        total_in += u["input_tokens"]
        total_out += u["output_tokens"]
        cost = None
        if have_prices:
            cost = (u["input_tokens"] * args.price_in + u["output_tokens"] * args.price_out) / 1_000_000
            total_cost += cost
        print(f"{row['id']}: {'refused' if res['refused'] else 'answered'}, "
              f"{u['input_tokens']} in / {u['output_tokens']} out, blocks: {', '.join(u.get('blocks', []))}"
              + (f", ${cost:.5f}" if cost is not None else ""))

        lines += [f"## {row['id']} [{row['difficulty']}] {row['question']}", ""]
        lines += [f"Expected page: {row['expected_source']}", ""]
        lines += ["### Answer", "", res["answer"], ""]
        if res["refused"]:
            lines += [f"(refused: {res['reason']}; closest distance {res['closest_distance']})", ""]
        for w in res["warnings"]:
            lines += [f"WARNING: {w}", ""]
        lines += ["### Sources built from metadata", ""]
        lines += [f"- [{c['n']}] {c['source']} - {c['heading']} (distance {c['distance']:.3f})"
                  for c in res["citations"]] or ["- none"]
        lines += ["", f"Tokens: {u['input_tokens']} in / {u['output_tokens']} out"
                      + f"; blocks: {', '.join(u.get('blocks', []))}; stop: {u.get('stop_reason')}"
                      + (f"; cost ${cost:.5f}" if cost is not None else ""), ""]
        lines += ["### Chunks Claude saw", ""]
        for i, c in enumerate(res["chunks"], start=1):
            lines += [f"**[{i}] {c['source']} - {c['heading']}** (distance {c['distance']:.3f})", "",
                      "```text", c["text"], "```", ""]
        lines += ["### Verdict (fill in by hand)", "", "grounded: yes / no", "correct: yes / no", "note:", "", "---", ""]

    n = len(questions)
    lines += ["## Totals", "",
              f"- questions: {n}", f"- input tokens: {total_in}", f"- output tokens: {total_out}",
              f"- average per question: {total_in / n:.0f} in / {total_out / n:.0f} out"]
    if have_prices:
        lines += [f"- total cost: ${total_cost:.5f}", f"- cost per question: ${total_cost / n:.5f}"]
    else:
        lines += ["- cost: pass --price-in and --price-out to compute it"]
    Path(args.out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nReport written to {args.out}")
    print(f"Average per question: {total_in / n:.0f} in / {total_out / n:.0f} out"
          + (f", ${total_cost / n:.5f}" if have_prices else ""))


if __name__ == "__main__":
    main()
