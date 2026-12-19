"""First call to the API: prints one short reply and the token usage."""
import anthropic

from config import MODEL_CHEAP


def main() -> None:
    client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from the environment
    response = client.messages.create(
        model=MODEL_CHEAP,
        max_tokens=200,
        messages=[{"role": "user", "content": "Reply with one short sentence confirming you can hear me."}],
    )
    print(response.content[0].text)
    print(response.usage)


if __name__ == "__main__":
    main()
