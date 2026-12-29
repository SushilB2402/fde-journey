from __future__ import annotations

import hashlib
import hmac
import json
import random
import time
from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class BackoffPolicy:
    max_attempts: int = 4
    base_delay_s: float = 1.0
    jitter_s: float = 0.25


def sign_payload(raw_body: bytes, secret: str, timestamp: int | None = None) -> tuple[str, str]:
    ts = int(time.time()) if timestamp is None else timestamp
    ts_str = str(ts)
    signed = ts_str.encode("utf-8") + b"." + raw_body
    sig = hmac.new(secret.encode("utf-8"), signed, hashlib.sha256).hexdigest()
    return ts_str, sig


def retry_delays(policy: BackoffPolicy, rng: random.Random) -> list[float]:
    delays: list[float] = []
    for attempt in range(policy.max_attempts - 1):
        delay = policy.base_delay_s * (2 ** attempt) + rng.uniform(0.0, policy.jitter_s)
        delays.append(round(delay, 4))
    return delays


def build_flaky_batch(total_orders: int = 50, seed: int = 42) -> list[dict[str, object]]:
    rng = random.Random(seed)
    events: list[dict[str, object]] = []
    for i in range(1, total_orders + 1):
        order_id = f"WEB-{i:03d}"
        base_event = {
            "event_id": f"evt-{i:03d}",
            "order_id": order_id,
            "updated_at": f"2026-12-23T10:{i % 60:02d}:00Z",
            "payload": {"item_count": (i % 4) + 1},
        }
        events.append({**base_event, "inject": "ok"})
        if i % 5 == 0:
            # Duplicate replay
            events.append({**base_event, "inject": "duplicate"})
        if i % 10 == 0:
            # Stale out-of-order update
            events.append({
                "event_id": f"evt-{i:03d}-stale",
                "order_id": order_id,
                "updated_at": "2026-12-23T08:00:00Z",
                "payload": {"item_count": 999},
                "inject": "stale",
            })
        if i == 7:
            events.append({**base_event, "event_id": "evt-bad-sig", "inject": "bad_signature"})
    rng.shuffle(events)
    return events


def simulate_dispatch(
    secret: str,
    post_fn: Callable[[bytes, dict[str, str]], int],
    total_orders: int = 50,
    seed: int = 42,
) -> dict[str, int]:
    batch = build_flaky_batch(total_orders=total_orders, seed=seed)
    stats = {"sent": 0, "rejected_400": 0, "retried": 0, "unique_orders_expected": total_orders}
    for item in batch:
        inject = str(item["inject"])
        body = json.dumps({k: v for k, v in item.items() if k != "inject"}).encode("utf-8")
        ts_str, sig = sign_payload(body, secret)
        if inject == "bad_signature":
            sig = "0" * 64
        headers = {"X-Signature-Timestamp": ts_str, "X-Signature-HMAC-SHA256": sig}
        status = post_fn(body, headers)
        if status == 200:
            stats["sent"] += 1
        elif status == 400:
            stats["rejected_400"] += 1
        else:
            stats["retried"] += 1
            ts_str, sig = sign_payload(body, secret)
            headers["X-Signature-Timestamp"] = ts_str
            headers["X-Signature-HMAC-SHA256"] = sig
            post_fn(body, headers)
    return stats
