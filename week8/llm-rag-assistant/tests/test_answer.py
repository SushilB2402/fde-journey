"""Offline tests: fake search and fake Claude, so no API key, index or network is needed."""
import sys
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

# retrieve.py imports chromadb at import time; stub it so these tests run anywhere.
for name in ("chromadb", "chromadb.utils", "chromadb.utils.embedding_functions"):
    sys.modules.setdefault(name, types.ModuleType(name))
sys.modules["chromadb.utils.embedding_functions"].SentenceTransformerEmbeddingFunction = object

import answer  # noqa: E402
from config import REFUSAL  # noqa: E402

HITS = [
    {"text": "Use UploadFile.", "source": "tutorial/request-files.md",
     "heading": "### `UploadFile` { #uploadfile }", "chunk_index": 3, "distance": 0.35},
    {"text": "Recap text.", "source": "tutorial/request-files.md",
     "heading": "## Recap { #recap }", "chunk_index": 9, "distance": 0.45},
    {"text": "Far away.", "source": "release.md", "heading": "## x", "chunk_index": 0, "distance": 0.9},
]


class FakeClient:
    def __init__(self, text, stop_reason="end_turn"):
        self.stop_reason = stop_reason
        self.calls = 0
        self.last = None
        outer = self

        class Messages:
            def create(self, **kw):
                outer.calls += 1
                outer.last = kw
                block = types.SimpleNamespace(type="text", text=text)
                usage = types.SimpleNamespace(input_tokens=100, output_tokens=20)
                return types.SimpleNamespace(
                    content=[block], usage=usage, stop_reason=outer.stop_reason
                )

        self.messages = Messages()


def run(monkeypatch, text, hits=HITS, stop_reason="end_turn"):
    monkeypatch.setattr(answer, "search", lambda q, k=3: hits)
    client = FakeClient(text, stop_reason)
    return answer.answer_question("q", client=client), client


def test_clean_heading():
    assert answer.clean_heading("### `UploadFile` { #uploadfile }") == "`UploadFile`"
    assert answer.clean_heading("# Request Files { #request-files }") == "Request Files"


def test_far_chunks_are_not_sent(monkeypatch):
    result, client = run(monkeypatch, "Use UploadFile [1].")
    assert "Far away." not in client.last["messages"][0]["content"]
    assert "[2]" in client.last["messages"][0]["content"]
    assert "[3]" not in client.last["messages"][0]["content"]


def test_citations_come_from_metadata(monkeypatch):
    result, _ = run(monkeypatch, "Use UploadFile [1]. See also [2].")
    assert [c["n"] for c in result["citations"]] == [1, 2]
    assert result["citations"][0]["source"] == "tutorial/request-files.md"
    assert result["citations"][0]["heading"] == "`UploadFile`"
    assert not result["warnings"] and not result["refused"]


def test_invented_citation_is_flagged_not_listed(monkeypatch):
    result, _ = run(monkeypatch, "Use UploadFile [1] and [7].")
    assert [c["n"] for c in result["citations"]] == [1]
    assert any("[7]" in w for w in result["warnings"])


def test_uncited_answer_is_flagged(monkeypatch):
    result, _ = run(monkeypatch, "Use UploadFile.")
    assert "no valid citation" in result["warnings"][0]


def test_model_refusal_returns_fixed_sentence_and_no_sources(monkeypatch):
    result, _ = run(monkeypatch, REFUSAL)
    assert result["refused"] and result["answer"] == REFUSAL and result["citations"] == []


def test_nothing_close_refuses_without_calling_claude(monkeypatch):
    far = [dict(HITS[2])]
    result, client = run(monkeypatch, "should not be used", hits=far)
    assert result["refused"] and result["answer"] == REFUSAL
    assert client.calls == 0


def test_partial_answer_with_refusal_sentence_is_kept_and_flagged(monkeypatch):
    text = f"Use UploadFile [1]. {REFUSAL}"
    result, _ = run(monkeypatch, text)
    assert not result["refused"]
    assert result["answer"] == text
    assert [c["n"] for c in result["citations"]] == [1]
    assert any("refusal sentence" in w for w in result["warnings"])


def test_truncated_answer_is_flagged(monkeypatch):
    result, _ = run(monkeypatch, "Use UploadFile [1] and send the header with the value", stop_reason="max_tokens")
    assert any("cut off" in w for w in result["warnings"])
