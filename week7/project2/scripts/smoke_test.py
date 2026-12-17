"""Smoke test for the deployed API (Week 7, D5).

Usage (PowerShell, from the project folder):
    $env:BASE_URL = "https://ca-fde-week7.gentlewater-6beeb1d2.uksouth.azurecontainerapps.io"
    $env:API_KEY  = Read-Host "API key"      # typed at the prompt, never saved in a file
    python scripts/smoke_test.py
    Remove-Item Env:API_KEY

Uses only the standard library. Exit code 0 means every check passed.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request

BASE_URL = os.environ.get("BASE_URL", "").rstrip("/")
API_KEY = os.environ.get("API_KEY", "")
TIMEOUT = 90  # the first request after scale-to-zero can be slow

results = []


def call(path, key=None):
    """Return (status_code, body_text, seconds)."""
    req = urllib.request.Request(BASE_URL + path)
    if key:
        req.add_header("X-API-Key", key)
    start = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            body = resp.read().decode("utf-8", "replace")
            return resp.status, body, time.perf_counter() - start
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        return e.code, body, time.perf_counter() - start


def check(name, ok, detail=""):
    results.append(ok)
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  ({detail})" if detail else ""))


def main():
    if not BASE_URL or not API_KEY:
        print("Set BASE_URL and API_KEY first (see the usage at the top of this file).")
        return 2

    # 1. First call: may include a cold start.
    code, body, secs = call("/health")
    check("/health returns 200", code == 200, f"{secs:.1f}s, first call, may include cold start")
    try:
        data = json.loads(body)
    except ValueError:
        data = {}
    check("/health reports database up", data.get("database") == "up", body[:80])

    # 2. Second call: warm.
    code, _, secs = call("/health")
    check("/health warm call is fast", code == 200 and secs < 3, f"{secs:.2f}s")

    # 3. Auth: no key and a wrong key must be rejected.
    code, _, _ = call("/records?limit=5")
    check("/records without a key returns 401", code == 401, f"got {code}")
    code, _, _ = call("/records?limit=5", key="wrong-key")
    check("/records with a wrong key returns 401", code == 401, f"got {code}")

    # 4. Auth: correct key works and returns the loaded data.
    code, body, _ = call("/records?limit=5", key=API_KEY)
    check("/records with the key returns 200", code == 200, f"got {code}")
    try:
        total = json.loads(body).get("total")
    except ValueError:
        total = None
    check("/records total is 85684", total == 85684, f"total={total}")

    # 5. Quality report.
    code, _, _ = call("/quality-report", key=API_KEY)
    check("/quality-report with the key returns 200", code == 200, f"got {code}")

    passed = sum(results)
    print(f"\n{passed}/{len(results)} checks passed")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
