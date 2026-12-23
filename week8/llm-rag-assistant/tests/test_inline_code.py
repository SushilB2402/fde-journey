"""Offline tests for inlining the docs_src code into the markdown pages."""
import sys
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

# index_docs.py imports chromadb at import time; stub it so these tests run anywhere.
for name in ("chromadb", "chromadb.utils", "chromadb.utils.embedding_functions"):
    sys.modules.setdefault(name, types.ModuleType(name))
sys.modules["chromadb.utils.embedding_functions"].SentenceTransformerEmbeddingFunction = object

import index_docs as ix  # noqa: E402

CODE = "line1\nline2\nline3\nline4\nline5\nline6\n"


def make_src(tmp_path):
    src = tmp_path / "docs_src"
    (src / "demo").mkdir(parents=True)
    (src / "demo" / "tutorial001.py").write_text(CODE, encoding="utf-8")
    return src


def new_stats():
    return {"inlined": 0, "repeats": 0, "missing": 0, "left_alone": 0, "code_chars": 0}


def test_highlighted_lines_picks_lines_and_marks_gaps():
    assert ix.highlighted_lines(CODE, "2") == "line2"
    assert ix.highlighted_lines(CODE, "1,3:4") == "line1\n# ...\nline3\nline4"
    assert ix.highlighted_lines(CODE, "99") == ""


def test_first_reference_inlines_the_whole_file(tmp_path):
    src, stats = make_src(tmp_path), new_stats()
    out = ix.inline_code("Intro\n\n{* ../../docs_src/demo/tutorial001.py hl[2] *}\n", src, stats)
    assert "```py\nline1\nline2\nline3\nline4\nline5\nline6\n```" in out
    assert "Example code (demo/tutorial001.py):" in out
    assert stats["inlined"] == 1 and stats["repeats"] == 0


def test_repeat_reference_inlines_only_the_highlighted_lines(tmp_path):
    src, stats = make_src(tmp_path), new_stats()
    text = "{* ../../docs_src/demo/tutorial001.py hl[1] *}\n\ntext\n\n{* ../../docs_src/demo/tutorial001.py hl[5:6] *}\n"
    out = ix.inline_code(text, src, stats)
    assert out.count("line1") == 1  # whole file once, not again
    assert "the lines this section is about:\n\n```py\nline5\nline6\n```" in out
    assert stats["inlined"] == 1 and stats["repeats"] == 1


def test_repeat_without_highlight_points_back(tmp_path):
    src, stats = make_src(tmp_path), new_stats()
    text = "{* ../../docs_src/demo/tutorial001.py *}\n{* ../../docs_src/demo/tutorial001.py *}\n"
    out = ix.inline_code(text, src, stats)
    assert "same file as shown earlier on this page" in out


def test_title_is_used_as_the_label(tmp_path):
    src, stats = make_src(tmp_path), new_stats()
    out = ix.inline_code('{* ../../docs_src/demo/tutorial001.py title["app/main.py"] *}\n', src, stats)
    assert "Example code (app/main.py):" in out


def test_missing_file_and_foreign_paths_are_left_alone(tmp_path):
    src, stats = make_src(tmp_path), new_stats()
    text = "{* ../../docs_src/demo/nope.py hl[1] *}\n{* ../../fastapi/openapi/docs.py *}\n"
    out = ix.inline_code(text, src, stats)
    assert out == text
    assert stats["missing"] == 1 and stats["left_alone"] == 1


def test_each_page_is_handled_separately(tmp_path):
    src = make_src(tmp_path)
    line = "{* ../../docs_src/demo/tutorial001.py *}\n"
    s1, s2 = new_stats(), new_stats()
    ix.inline_code(line, src, s1)
    ix.inline_code(line, src, s2)
    assert s1["inlined"] == 1 and s2["inlined"] == 1  # a new page gets the whole file again
