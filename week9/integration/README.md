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
