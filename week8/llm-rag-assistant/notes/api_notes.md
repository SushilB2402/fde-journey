# API Notes

- Store `ANTHROPIC_API_KEY` in `.env` or environment variables; never commit secrets.
- Use `temperature=0` for deterministic JSON extraction.
- L1: monthly spend limit USD 3 (credit USD 5), email alert at USD 3. Set 19 Dec 2026.
- L2: vague prompt never validated (run 1 cut off at max_tokens 400, run 2 added prose after the JSON fence). precise and few_shot validated; date is null for ambiguous 03/04/2026 by design. anthropic 2.23.0 rejected the temperature argument, so it was removed (the earlier temperature=0 note no longer applies) and outputs can vary between runs.
