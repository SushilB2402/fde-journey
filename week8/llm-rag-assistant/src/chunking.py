from __future__ import annotations

import argparse
import re
from dataclasses import dataclass
from pathlib import Path

HEADING_RE = re.compile(r"^(#{1,6})\s+(.*)$")
FENCE_RE = re.compile(r"^```")


@dataclass
class Chunk:
    text: str
    source: str
    heading: str
    chunk_index: int

    def to_dict(self) -> dict[str, object]:
        return {
            "source": self.source,
            "heading": self.heading,
            "chunk_index": self.chunk_index,
            "chars": len(self.text),
            "text": self.text,
        }


def split_by_headings(markdown_text: str) -> list[tuple[str, str]]:
    """Return (heading, section_body) pairs. Headings inside ``` code fences are ignored."""
    sections: list[tuple[str, list[str]]] = []
    current_heading = "(document root)"
    current_lines: list[str] = []
    in_fence = False

    for line in markdown_text.splitlines():
        if FENCE_RE.match(line.strip()):
            in_fence = not in_fence
            current_lines.append(line)
            continue

        if not in_fence:
            match = HEADING_RE.match(line)
            if match:
                if any(l.strip() for l in current_lines):
                    sections.append((current_heading, current_lines))
                current_heading = f"{match.group(1)} {match.group(2).strip()}"
                current_lines = []
                continue

        current_lines.append(line)

    if any(l.strip() for l in current_lines):
        sections.append((current_heading, current_lines))

    return [(heading, "\n".join(lines).strip()) for heading, lines in sections]


def _split_blocks_respecting_fences(body: str) -> list[str]:
    """Split section text on blank lines while keeping ``` code blocks together."""
    blocks: list[str] = []
    buf: list[str] = []
    in_fence = False

    for line in body.splitlines():
        if FENCE_RE.match(line.strip()):
            in_fence = not in_fence
            buf.append(line)
            continue

        if not in_fence and not line.strip():
            if buf:
                blocks.append("\n".join(buf).strip())
                buf = []
            continue

        buf.append(line)

    if buf:
        blocks.append("\n".join(buf).strip())

    return [b for b in blocks if b]


def _split_oversized(block: str, limit: int) -> list[str]:
    """Break one block that is longer than `limit` into pieces of at most `limit` characters.

    Split on line boundaries first; a single line longer than `limit` is cut by characters.
    """
    pieces: list[str] = []
    buf = ""
    for line in block.splitlines():
        while len(line) > limit:  # a single very long line
            if buf:
                pieces.append(buf)
                buf = ""
            pieces.append(line[:limit])
            line = line[limit:]
        candidate = f"{buf}\n{line}" if buf else line
        if len(candidate) <= limit:
            buf = candidate
        else:
            pieces.append(buf)
            buf = line
    if buf:
        pieces.append(buf)
    return [p for p in pieces if p.strip()]


def _overlap_tail(previous: str, overlap: int) -> str:
    """Last `overlap` characters of the previous chunk, trimmed so it starts at a word boundary."""
    if overlap <= 0 or len(previous) <= overlap:
        return ""
    tail = previous[-overlap:]
    cut = re.search(r"\s", tail)
    return tail[cut.end():].strip() if cut else ""


def chunk_markdown_text(
    markdown_text: str,
    source: str,
    chunk_size: int = 800,
    overlap: int = 100,
) -> list[Chunk]:
    """Split by heading, then pack paragraphs into chunks of at most `chunk_size` characters.

    Every chunk is <= chunk_size characters, including its overlap with the previous chunk.
    """
    if overlap >= chunk_size:
        raise ValueError("overlap must be smaller than chunk_size")

    chunks: list[Chunk] = []
    idx = 0

    for heading, body in split_by_headings(markdown_text):
        pieces: list[str] = []
        for block in _split_blocks_respecting_fences(body):
            pieces.extend([block] if len(block) <= chunk_size else _split_oversized(block, chunk_size))

        current = ""
        for piece in pieces:
            candidate = f"{current}\n\n{piece}" if current else piece
            if len(candidate) <= chunk_size:
                current = candidate
                continue

            chunks.append(Chunk(text=current, source=source, heading=heading, chunk_index=idx))
            idx += 1

            tail = _overlap_tail(current, overlap)
            with_tail = f"{tail}\n\n{piece}" if tail else piece
            current = with_tail if len(with_tail) <= chunk_size else piece

        if current:
            chunks.append(Chunk(text=current, source=source, heading=heading, chunk_index=idx))
            idx += 1

    return chunks


def chunk_file(path: Path, chunk_size: int = 800, overlap: int = 100) -> list[Chunk]:
    text = path.read_text(encoding="utf-8")
    return chunk_markdown_text(text, source=path.as_posix(), chunk_size=chunk_size, overlap=overlap)


def main() -> None:
    parser = argparse.ArgumentParser(description="Chunk markdown files by heading then size.")
    parser.add_argument("files", nargs="+", type=Path, help="Markdown files to chunk")
    parser.add_argument("--chunk-size", type=int, default=800)
    parser.add_argument("--overlap", type=int, default=100)
    args = parser.parse_args()

    for file_path in args.files:
        chunks = chunk_file(file_path, chunk_size=args.chunk_size, overlap=args.overlap)
        longest = max((len(c.text) for c in chunks), default=0)
        print(f"{file_path}: {len(chunks)} chunks, longest {longest} chars (limit {args.chunk_size})")
        for c in chunks[:3]:
            preview = c.text.replace("\n", " ")[:90]
            print(f"  [{c.chunk_index}] heading={c.heading!r} chars={len(c.text)} | {preview}")


if __name__ == "__main__":
    main()
