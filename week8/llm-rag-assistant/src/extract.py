from __future__ import annotations

import json
import re
from typing import Literal
import anthropic
from pydantic import ValidationError

from src.config import MODEL_CHEAP
from src.schema import EmailFields, ExtractionError

PromptVariant = Literal["vague", "precise", "few_shot"]

FEW_SHOT_EXAMPLE = """Example input:
From: Priya Nair
Hi Sam, confirming our call with Liam on 12/05/2026. No invoice attached yet.

Example JSON:
{"sender_name":"Priya Nair","people":["Sam","Liam"],"date":null,"amount":null,"currency":null,"summary":"Confirming a call with Liam; no invoice provided."}"""


def build_system_prompt(variant: PromptVariant) -> str:
    if variant == "vague":
        return "Extract fields from this email as JSON."

    base = (
        "You extract structured data from emails. Return ONLY a single valid JSON object "
        "matching this exact schema:\n"
        '{"sender_name": string|null, "people": [string], "date": "YYYY-MM-DD"|null, '
        '"amount": number|null, "currency": "USD"|"GBP"|"EUR"|null, "summary": string}\n'
        "Rules:\n"
        "- Never invent missing values. Use null for missing or ambiguous fields (e.g. 03/04/2026).\n"
        "- Do not wrap the JSON in markdown fences unless requested."
    )
    if variant == "few_shot":
        return f"{base}\n\n{FEW_SHOT_EXAMPLE}"
    return base


def strip_code_fences(text: str) -> str:
    cleaned = text.strip()
    match = re.search(r"```(?:json)?\s*\n?(.*?)\n?\s*```", cleaned, flags=re.DOTALL | re.IGNORECASE)
    return match.group(1).strip() if match else cleaned


def parse_email_fields(raw_text: str) -> EmailFields | ExtractionError:
    candidate = strip_code_fences(raw_text)
    try:
        payload = json.loads(candidate)
    except json.JSONDecodeError as exc:
        return ExtractionError(
            error_type="JSONDecodeError",
            message=str(exc),
            raw_output=raw_output if (raw_output := raw_text) else "",
        )

    try:
        return EmailFields.model_validate(payload)
    except ValidationError as exc:
        return ExtractionError(
            error_type="ValidationError",
            message=exc.errors()[0]["msg"] if exc.errors() else str(exc),
            raw_output=raw_text,
        )


def extract_email(email_text: str, variant: PromptVariant = "few_shot") -> EmailFields | ExtractionError:
    client = anthropic.Anthropic()
    response = client.messages.create(
        model=MODEL_CHEAP,
        max_tokens=400,
        system=build_system_prompt(variant),
        messages=[{"role": "user", "content": email_text}],
    )
    text_blocks = [
        block.text
        for block in response.content
        if getattr(block, "type", None) == "text" and hasattr(block, "text")
    ]
    raw_text = "\n".join(text_blocks).strip()
    return parse_email_fields(raw_text) 

if __name__ == "__main__":
    synthetic_email = (
        "From: Hannah Brooks\n"
        "Subject: Renewal quote\n"
        "Hi David, attaching the renewal estimate for £1,250.00 due on 03/04/2026. "
        "Please loop in Claire before sign-off."
    )
    for mode in ("vague", "precise", "few_shot"):
        result = extract_email(synthetic_email, variant=mode)
        print(f"[{mode}] {type(result).__name__}: {result.model_dump_json()}")

    # Checkpoint test: deliberately bad reply must return ExtractionError, not crash
    bad_reply = '```json\n{"sender_name": "Test", "date": "03/04/2026", "amount": "lots"}\n```'
    bad_result = parse_email_fields(bad_reply)
    print(f"[bad_reply] {type(bad_result).__name__}: {bad_result.model_dump_json()}")