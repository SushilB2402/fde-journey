"""L4: run the forced-tool extraction over the 20 synthetic emails and score it.

Usage (from the project root):
    python -m src.run_extraction
    python -m src.run_extraction --out outputs/extraction_results_run2.jsonl
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import anthropic
from pydantic import ValidationError

from src.config import MODEL_CHEAP
from src.schema import EmailFields, ExtractionError
from src.tool_demo import RECORD_EMAIL_TOOL

EMAIL_DIR = Path("data/emails")
EXPECTED_CSV = EMAIL_DIR / "expected.csv"

# Run 1 prompt. After reading the failures, change this ONE thing, re-run with a new --out, and compare.
SYSTEM_PROMPT = (
    "Extract structured fields from the email by calling record_email_fields. "
    "Use null for missing or ambiguous dates/amounts/currencies; never guess. "
    "For date, use the payment due date or the event date; if the email gives several dates, "
    "use the due date or the new date. A numeric date such as 04/05/2026, where the day and "
    "month could be swapped, is ambiguous, so return null."
)


def extract(client: anthropic.Anthropic, email_text: str) -> EmailFields | ExtractionError:
    try:
        response = client.messages.create(
            model=MODEL_CHEAP,
            max_tokens=500,
            system=SYSTEM_PROMPT,
            tools=[RECORD_EMAIL_TOOL],
            tool_choice={"type": "tool", "name": "record_email_fields"},
            messages=[{"role": "user", "content": email_text}],
        )
    except anthropic.APIError as exc:  # one bad call must not stop the run
        return ExtractionError(error_type=type(exc).__name__, message=str(exc)[:200], raw_output="")

    block = next(
        (b for b in response.content if getattr(b, "type", None) == "tool_use" and b.name == "record_email_fields"),
        None,
    )
    if block is None:
        return ExtractionError(
            error_type="MissingToolUseError",
            message="No record_email_fields tool_use block.",
            raw_output=repr(response.content)[:500],
        )
    try:
        return EmailFields.model_validate(block.input)
    except ValidationError as exc:
        return ExtractionError(
            error_type="ValidationError",
            message=exc.errors()[0]["msg"] if exc.errors() else str(exc),
            raw_output=json.dumps(block.input),
        )


def load_expected() -> dict[str, dict[str, object]]:
    expected: dict[str, dict[str, object]] = {}
    with EXPECTED_CSV.open(encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            expected[row["file"]] = {
                "date": row["expected_date"] or None,
                "amount": float(row["expected_amount"]) if row["expected_amount"] else None,
                "currency": row["expected_currency"] or None,
                "note": row["note"],
            }
    return expected


def amounts_match(got: float | None, want: float | None) -> bool:
    if got is None or want is None:
        return got is None and want is None
    return abs(got - want) < 0.005


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="outputs/extraction_results.jsonl")
    args = parser.parse_args()

    expected = load_expected()
    files = sorted(EMAIL_DIR.glob("email_*.txt"))
    if not files:
        raise SystemExit(f"No email_*.txt files found in {EMAIL_DIR}")

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    client = anthropic.Anthropic()
    n_valid = n_correct = n_currency = 0
    problems: list[str] = []

    with out_path.open("w", encoding="utf-8") as out:
        for path in files:
            result = extract(client, path.read_text(encoding="utf-8"))
            want = expected[path.name]
            row: dict[str, object] = {"file": path.name, "valid": isinstance(result, EmailFields)}
            if isinstance(result, EmailFields):
                n_valid += 1
                date_ok = result.date == want["date"]
                amount_ok = amounts_match(result.amount, want["amount"])
                cur_ok = result.currency == want["currency"]
                n_currency += cur_ok
                if date_ok and amount_ok:
                    n_correct += 1
                else:
                    problems.append(
                        f"{path.name}: date {result.date!r} (want {want['date']!r}), "
                        f"amount {result.amount!r} (want {want['amount']!r})  [{want['note']}]"
                    )
                row.update(fields=result.model_dump(), date_ok=date_ok, amount_ok=amount_ok, currency_ok=cur_ok)
            else:
                problems.append(f"{path.name}: INVALID {result.error_type}: {result.message}")
                row.update(error=result.model_dump())
            out.write(json.dumps(row) + "\n")

    total = len(files)
    print(f"Valid against schema:      {n_valid}/{total} ({n_valid / total:.0%})")
    print(f"Valid and date+amount ok:  {n_correct}/{total} ({n_correct / total:.0%}); {n_correct}/{n_valid or 1} of the valid ones")
    print(f"Currency correct (valid):  {n_currency}/{n_valid or 1}")
    print(f"Results written to {out_path}")
    if problems:
        print("\nProblems:")
        for line in problems:
            print(" -", line)


if __name__ == "__main__":
    main()
