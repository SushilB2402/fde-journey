import random
import re

import pytest

from src.chunking import chunk_markdown_text, split_by_headings

WORDS = "alpha beta gamma delta path operation query parameter response model router async await".split()


def _para(rng: random.Random, n: int) -> str:
    return " ".join(rng.choice(WORDS) for _ in range(n)) + "."


def _document() -> str:
    rng = random.Random(1)
    bullets = "\n".join(f"- note {i}: " + _para(rng, 12) for i in range(18))  # over 1,500 chars, no blank lines
    code = "```python\n" + "\n".join(f"x{i} = compute({i})  # step" for i in range(80)) + "\n```"
    return (
        "# API Notes\n\n" + bullets
        + "\n\n## Prose\n\n" + "\n\n".join(_para(rng, 40) for _ in range(8))
        + "\n\n## Code\n\n" + code
        + "\n\n## Long line\n\n" + ("z" * 2500)
        + "\n\n## Heading in fence\n\n```\n# not a heading\n```\n\n## Tiny\n\nshort."
    )


@pytest.mark.parametrize("size,overlap", [(400, 50), (800, 100), (1600, 100)])
def test_no_chunk_exceeds_size_and_no_text_is_lost(size: int, overlap: int) -> None:
    doc = _document()
    chunks = chunk_markdown_text(doc, "x.md", size, overlap)
    assert max(len(c.text) for c in chunks) <= size
    assert [c.chunk_index for c in chunks] == list(range(len(chunks)))
    joined = " ".join(c.text for c in chunks)
    bodies = " ".join(body for _, body in split_by_headings(doc))
    for word in set(re.findall(r"\S+", bodies)):
        assert word in joined or word[:20] in joined


def test_long_bullet_list_is_split() -> None:
    chunks = chunk_markdown_text(_document(), "x.md", 800, 100)
    assert len([c for c in chunks if c.heading == "# API Notes"]) >= 2


def test_heading_inside_code_fence_is_ignored() -> None:
    headings = {c.heading for c in chunk_markdown_text(_document(), "x.md", 800, 100)}
    assert "# not a heading" not in headings


def test_edge_cases() -> None:
    assert chunk_markdown_text("", "e.md") == []
    assert len(chunk_markdown_text("# T\n\nhello", "e.md")) == 1
    with pytest.raises(ValueError):
        chunk_markdown_text("x", "e.md", 100, 100)
