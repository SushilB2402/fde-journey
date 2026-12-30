# Integration Module

## Setup
```bash
python -m venv .venv
source .venv/bin/activate  # or .venv\Scripts\activate on Windows
pip install -r requirements.txt
```

## Run Tests
```bash
pytest -v
```

## Run API
```bash
uvicorn app:app --reload
```

## Flaky upstream demo
Run: python flaky_demo.py
```
delivery 17: simulated timeout, sending again
delivery 33: receiver stopped
delivery 33: receiver restarted
delivery 34: simulated timeout, sending again
delivery 51: simulated timeout, sending again
delivery 61: got 400, retrying
events in batch: 66
accepted: 52
connection failures: 1
duplicate_ignored: 13
rejected with 400: 1
stale_ignored: 4
timeouts (reply lost, sent again): 3
expected orders: 50
stored rows: 50
orders missing or out of date: 0
RESULT: PASS
```
