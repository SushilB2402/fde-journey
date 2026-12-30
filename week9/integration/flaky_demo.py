import json
import os
import random
import sqlite3
import subprocess
import sys
import time
from collections import Counter
from contextlib import closing
from pathlib import Path

import httpx

from flaky_sender import BackoffPolicy, build_flaky_batch, retry_delays, sign_payload

PORT = 8765
URL = f"http://127.0.0.1:{PORT}/webhooks/orders"
DB_PATH = Path(__file__).with_name("demo.db")
TOTAL_ORDERS = 50
SEED = 42


def start_receiver() -> subprocess.Popen:
    process = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app:app", "--port", str(PORT), "--log-level", "warning"],
        cwd=Path(__file__).parent,
        env={**os.environ, "WEEK9_DB_PATH": str(DB_PATH)},
    )
    for _ in range(50):
        if process.poll() is not None:
            break
        try:
            httpx.get(URL, timeout=1)
            return process
        except httpx.TransportError:
            time.sleep(0.2)
    process.kill()
    raise SystemExit("Receiver did not start")


def stop_receiver(process: subprocess.Popen) -> None:
    process.terminate()
    process.wait(timeout=10)


def post(body: bytes, secret: str, bad_signature: bool) -> httpx.Response | None:
    timestamp, signature = sign_payload(body, secret)
    if bad_signature:
        signature = "0" * 64
    headers = {"X-Signature-Timestamp": timestamp, "X-Signature-HMAC-SHA256": signature}
    try:
        return httpx.post(URL, content=body, headers=headers, timeout=5)
    except httpx.TransportError:
        return None


def main() -> None:
    secret = os.environ["WEBHOOK_SECRET"]
    DB_PATH.unlink(missing_ok=True)
    batch = build_flaky_batch(total_orders=TOTAL_ORDERS, seed=SEED)
    delays = retry_delays(BackoffPolicy(base_delay_s=0.2, jitter_s=0.05), random.Random(SEED))
    stats = Counter()
    restart_at = len(batch) // 2
    receiver = start_receiver()
    try:
        for number, item in enumerate(batch, start=1):
            body = json.dumps({k: v for k, v in item.items() if k != "inject"}).encode()
            bad_signature = item["inject"] == "bad_signature"
            lose_response = number % 17 == 0
            receiver_down = number == restart_at
            if receiver_down:
                stop_receiver(receiver)
                print(f"delivery {number}: receiver stopped")
            for attempt in range(len(delays) + 1):
                response = post(body, secret, bad_signature and attempt == 0)
                if response is None:
                    stats["connection failures"] += 1
                    if receiver_down:
                        receiver = start_receiver()
                        receiver_down = False
                        print(f"delivery {number}: receiver restarted")
                elif response.status_code != 200:
                    stats[f"rejected with {response.status_code}"] += 1
                    print(f"delivery {number}: got {response.status_code}, retrying")
                else:
                    stats[response.json()["status"]] += 1
                    if not lose_response:
                        break
                    lose_response = False
                    stats["timeouts (reply lost, sent again)"] += 1
                    print(f"delivery {number}: simulated timeout, sending again")
                if attempt < len(delays):
                    time.sleep(delays[attempt])
            else:
                stats["gave up"] += 1
    finally:
        stop_receiver(receiver)

    with closing(sqlite3.connect(DB_PATH)) as db:
        rows = db.execute("SELECT order_id, updated_at, payload_json FROM orders").fetchall()
    newest = {}
    for item in batch:
        current = newest.get(item["order_id"])
        if current is None or item["updated_at"] > current[0]:
            newest[item["order_id"]] = (item["updated_at"], item["payload"])
    stored = {order_id: (updated_at, json.loads(payload)) for order_id, updated_at, payload in rows}
    wrong = sum(1 for order_id, value in newest.items() if stored.get(order_id) != value)

    print(f"events in batch: {len(batch)}")
    for name, count in sorted(stats.items()):
        print(f"{name}: {count}")
    print(f"expected orders: {TOTAL_ORDERS}")
    print(f"stored rows: {len(rows)}")
    print(f"orders missing or out of date: {wrong}")
    ok = len(rows) == TOTAL_ORDERS and wrong == 0 and not stats["gave up"]
    print("RESULT: PASS" if ok else "RESULT: FAIL")
    if not ok:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
