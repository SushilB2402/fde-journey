from __future__ import annotations

import json
import anthropic
from pydantic import ValidationError

from src.config import MODEL_CHEAP
from src.schema import EmailFields, ExtractionError

EXCHANGE_RATES_TO_GBP: dict[str, float] = {
    "GBP": 1.0,
    "USD": 0.79,
    "EUR": 0.84,
}


def lookup_exchange_rate(currency: str) -> dict[str, object]:
    code = currency.strip().upper()
    if code not in EXCHANGE_RATES_TO_GBP:
        return {"currency": code, "rate_to_gbp": None, "error": "Unsupported currency"}
    return {"currency": code, "rate_to_gbp": EXCHANGE_RATES_TO_GBP[code]}


EXCHANGE_RATE_TOOL = {
    "name": "lookup_exchange_rate",
    "description": "Look up the approximate exchange rate from a 3-letter currency code to GBP.",
    "input_schema": {
        "type": "object",
        "properties": {
            "currency": {
                "type": "string",
                "description": "3-letter ISO currency code, e.g. USD, EUR, GBP",
            }
        },
        "required": ["currency"],
    },
}


def run_exchange_rate_demo(client: anthropic.Anthropic) -> str:
    messages: list[dict[str, object]] = [
        {
            "role": "user",
            "content": "Convert 1,250 USD and 500 EUR to GBP using lookup_exchange_rate, then summarize.",
        }
    ]

    for _ in range(5):
        response = client.messages.create(
            model=MODEL_CHEAP,
            max_tokens=500,
            system="You are a helpful assistant. Use tools for currency rates rather than guessing.",
            tools=[EXCHANGE_RATE_TOOL],
            messages=messages,
        )

        # Preserve assistant blocks (including thinking/tool_use) in conversation history
        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason == "end_turn":
            text_parts = [
                block.text
                for block in response.content
                if getattr(block, "type", None) == "text" and hasattr(block, "text")
            ]
            return "\n".join(text_parts).strip()

        tool_results = []
        for block in response.content:
            if getattr(block, "type", None) == "tool_use" and block.name == "lookup_exchange_rate":
                currency = str(block.input.get("currency", ""))
                result = lookup_exchange_rate(currency)
                tool_results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": json.dumps(result),
                    }
                )

        if not tool_results:
            raise RuntimeError(f"Stopped with {response.stop_reason} but no tool_use blocks to fulfill.")

        messages.append({"role": "user", "content": tool_results})

    raise RuntimeError("Tool loop reached max iterations (5) without end_turn.")


RECORD_EMAIL_TOOL = {
    "name": "record_email_fields",
    "description": "Record structured fields extracted from an email.",
    "input_schema": EmailFields.model_json_schema(),
}


def extract_with_forced_tool(client: anthropic.Anthropic, email_text: str) -> EmailFields | ExtractionError:
    response = client.messages.create(
        model=MODEL_CHEAP,
        max_tokens=500,
        system=(
            "Extract structured fields from the email by calling record_email_fields. "
            "Use null for missing or ambiguous dates/amounts/currencies; never guess."
        ),
        tools=[RECORD_EMAIL_TOOL],
        tool_choice={"type": "tool", "name": "record_email_fields"},
        messages=[{"role": "user", "content": email_text}],
    )

    tool_block = next(
        (
            block
            for block in response.content
            if getattr(block, "type", None) == "tool_use" and block.name == "record_email_fields"
        ),
        None,
    )
    if tool_block is None:
        return ExtractionError(
            error_type="MissingToolUseError",
            message="Model did not return a record_email_fields tool_use block.",
            raw_output=repr(response.content),
        )

    try:
        return EmailFields.model_validate(tool_block.input)
    except ValidationError as exc:
        return ExtractionError(
            error_type="ValidationError",
            message=exc.errors()[0]["msg"] if exc.errors() else str(exc),
            raw_output=json.dumps(tool_block.input),
        )


if __name__ == "__main__":
    client = anthropic.Anthropic()

    print("=== Schema inspection ===")
    print(json.dumps(EmailFields.model_json_schema(), indent=2))

    print("\n=== Tool round-trip ===")
    summary = run_exchange_rate_demo(client)
    print(summary)

    print("\n=== Forced tool extraction (3 synthetic emails) ===")
    sample_emails = [
        (
            "From: Hannah Brooks\nSubject: Renewal quote\n"
            "Hi David, attaching the renewal estimate for £1,250.00 due on 03/04/2026. "
            "Please loop in Claire before sign-off."
        ),
        (
            "From: Priya Nair\nSubject: Call confirmation\n"
            "Hi Sam, confirming our call with Liam tomorrow. No invoice attached."
        ),
        (
            "From: Marcus Reid\nSubject: Hosting invoice\n"
            "Invoice #409 for 320 EUR is due 2026-05-15. CC Rachel."
        ),
    ]
    for i, email in enumerate(sample_emails, start=1):
        res = extract_with_forced_tool(client, email)
        print(f"[email_{i}] {type(res).__name__}: {res.model_dump_json()}")