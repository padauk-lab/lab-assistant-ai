"""Ingest PDF or text files: split into chunks, embed them, store them in rag_chunks.

Usage:
    uv run python -m rag.ingest path/to/file.pdf [more files ...]
"""

import argparse
import re
import sys
from pathlib import Path

from pypdf import PdfReader

CHUNK_SIZE = 500
CHUNK_OVERLAP = 50
TEXT_SUFFIXES = {".txt", ".md"}

SENTENCE_END = re.compile(r"(?<=[。！？])|(?<=[.!?])\s+|\n\s*\n")


def split_sentences(text: str) -> list[str]:
    """Split text into sentences, keeping the 。 or . at the end of each one."""
    parts = SENTENCE_END.split(text)
    return [re.sub(r"\s+", " ", p).strip() for p in parts if p and p.strip()]


def hard_cut(text: str, size: int, overlap: int) -> list[str]:
    """Old method: cut every `size` characters, with `overlap` characters shared."""
    step = size - overlap
    pieces = []
    for start in range(0, len(text), step):
        pieces.append(text[start : start + size])
        if start + size >= len(text):
            break
    return pieces


def chunk_text(text: str, size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    """Split text into chunks of whole sentences, each at most `size` characters.

    Each new chunk starts with the last sentence of the previous one (if it fits),
    so a question about that sentence finds full context in either chunk.
    A sentence longer than `size` is cut every `size` characters instead.
    """
    if size <= 0:
        raise ValueError("size must be positive")
    if not 0 <= overlap < size:
        raise ValueError("overlap must be at least 0 and smaller than size")

    # 1. Sentences, with any too-long sentence cut into smaller pieces.
    pieces = []
    for sentence in split_sentences(text):
        if len(sentence) > size:
            pieces.extend(hard_cut(sentence, size, overlap))
        else:
            pieces.append(sentence)

    # 2. Pack pieces into chunks.
    chunks = []
    current = []  # the pieces in the box we are filling now
    for piece in pieces:
        if current and len(" ".join([*current, piece])) > size:
            chunks.append(" ".join(current))  # box is full: close it
            last = current[-1]
            current = [last] if len(last) + 1 + len(piece) <= size else []  # overlap
        current.append(piece)
    if current:
        chunks.append(" ".join(current))  # don't forget the last box
    return chunks


def load_pages(path: Path) -> list[tuple[int | None, str]]:
    """Return (page number, text) pairs. Page numbers start at 1; plain text files get None."""
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        reader = PdfReader(path)
        return [(i, page.extract_text() or "") for i, page in enumerate(reader.pages, start=1)]
    if suffix in TEXT_SUFFIXES:
        return [(None, path.read_text(encoding="utf-8"))]
    raise ValueError(f"Unsupported file type: {path.name} (use .pdf, .txt or .md)")


def chunk_file(path: Path, size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[dict]:
    """Split a file into chunks with metadata: text, source (file name), page, chunk_index."""
    chunks = []
    for page, page_text in load_pages(path):
        for piece in chunk_text(page_text, size, overlap):
            chunks.append(
                {"text": piece, "source": path.name, "page": page, "chunk_index": len(chunks)}
            )
    return chunks


def ingest_file(path: Path, conn) -> int:
    """Chunk, embed and store one file. Re-ingesting a file replaces its old chunks."""
    import numpy as np

    from rag.embed import embed_documents

    chunks = chunk_file(path)
    vectors = [np.array(v, dtype=np.float32) for v in embed_documents([c["text"] for c in chunks])]
    with conn.transaction(), conn.cursor() as cur:
        cur.execute("DELETE FROM rag_chunks WHERE source = %s", (path.name,))
        cur.executemany(
            "INSERT INTO rag_chunks (source, page, chunk_index, text, embedding) "
            "VALUES (%s, %s, %s, %s, %s)",
            [
                (c["source"], c["page"], c["chunk_index"], c["text"], vec)
                for c, vec in zip(chunks, vectors, strict=True)
            ],
        )
    return len(chunks)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Ingest PDF or text files into rag_chunks.")
    parser.add_argument("files", nargs="+", type=Path)
    args = parser.parse_args(argv)

    from rag.db import connect

    with connect() as conn:
        for path in args.files:
            if not path.is_file():
                print(f"Skipped {path}: file not found", file=sys.stderr)
                continue
            count = ingest_file(path, conn)
            print(f"Ingested {path.name}: {count} chunks")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
