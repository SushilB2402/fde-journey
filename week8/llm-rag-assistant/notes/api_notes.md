# API Notes

- Store `ANTHROPIC_API_KEY` in `.env` or environment variables; never commit secrets.
- Use `temperature=0` for deterministic JSON extraction.
- L1: monthly spend limit USD 3 (credit USD 5), email alert at USD 3. Set 19 Dec 2026.
- L2: vague prompt never validated (run 1 cut off at max_tokens 400, run 2 added prose after the JSON fence). precise and few_shot validated; date is null for ambiguous 03/04/2026 by design. anthropic 2.23.0 rejected the temperature argument, so it was removed (the earlier temperature=0 note no longer applies) and outputs can vary between runs.
- L3: tool round trip completed (end_turn; converted 1,250 USD and 500 EUR with lookup rates). Forced tool call record_email_fields returned input that validated for 3 of 3 emails. Decision for L4: use the forced tool call, because it removes fence and JSON parse failures; keep the null and never-invent rules in the system prompt.
- L3 rerun: forced tool call returned 2026-04-03 for the ambiguous 03/04/2026 (an earlier run returned null), and dropped an addressee from people. Runs vary and valid is not the same as correct. For L4, expected.csv records null for ambiguous dates and compares date and amount, not people.
L4: baseline on 20 synthetic emails: 20/20 valid, 18/20 correct date and amount (email_13 guessed an ambiguous date, email_18 picked the issue date). One prompt change (date definition plus ambiguous-date rule): 20/20 valid, 20/20 correct. Tuned on the same 20 emails, so the improvement is optimistic.