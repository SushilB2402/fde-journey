import argparse
import re
from datetime import datetime
from pathlib import Path

from sqlalchemy import create_engine, text

from load import describe_target_db, get_db_url

RULE_ROW = re.compile(
    r"^\|\s*(QR-\d+)\s*\|.*\|\s*(ERROR|WARNING)\s*\|\s*(PASS|FAIL)\s*\|\s*([\d,]+)\s*\|\s*([\d,]+)\s*\|$"
)
RUN_TIME = re.compile(r"Run time \(UTC\):\*\*\s*`(\d{4}-\d{2}-\d{2} \d{2}:\d{2})")

QUALITY_SQL = text("""
    INSERT INTO quality_results (run_id, rule_id, severity, status, failed_count, total_count, checked_at)
    VALUES (:run_id, :rule_id, :severity, :status, :failed_count, :total_count, now())
    ON CONFLICT (run_id, rule_id) DO UPDATE
    SET severity = EXCLUDED.severity,
        status = EXCLUDED.status,
        failed_count = EXCLUDED.failed_count,
        total_count = EXCLUDED.total_count,
        checked_at = now()
""")


def parse_report(path: Path, run_id: str | None):
    rules = []
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        m = RUN_TIME.search(line)
        if m and run_id is None:
            stamp = datetime.strptime(m.group(1), "%Y-%m-%d %H:%M")
            run_id = "week5_" + stamp.strftime("%Y%m%d_%H%M")
        m = RULE_ROW.match(line)
        if m:
            rules.append({
                "rule_id": m.group(1),
                "severity": m.group(2).upper(),
                "status": m.group(3),
                "failed_count": int(m.group(4).replace(",", "")),
                "total_count": int(m.group(5).replace(",", "")),
            })
    if run_id is None:
        raise ValueError("No run time found in the report; pass --run-id.")
    if len(rules) != 10:
        raise ValueError(f"Expected 10 rule rows, found {len(rules)}.")
    return run_id, rules

def main():
    parser = argparse.ArgumentParser(description="Load Week 5 quality rule results into quality_results.")
    parser.add_argument("report_path", type=Path, help="Path to week5 reports/latest.md")
    parser.add_argument("--run-id", type=str, default=None, help="Override the run id (default: week5_<run time>).")
    parser.add_argument("--db-name", type=str, default=None)
    args = parser.parse_args()

    run_id, rules = parse_report(args.report_path, args.run_id)
    db_url = get_db_url(db_name=args.db_name)
    print(f"Starting quality load run_id={run_id} target=({describe_target_db(db_url)})")
    engine = create_engine(db_url, future=True)
    with engine.begin() as conn:
        for rule in rules:
            conn.execute(QUALITY_SQL, {"run_id": run_id, **rule})
    print(f"Done. Upserted {len(rules)} rules.")


if __name__ == "__main__":
    main()