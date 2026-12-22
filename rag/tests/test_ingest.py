from pathlib import Path

import pytest

from rag import config
from rag.ingest import chunk_file, chunk_text, ingest_file, load_pages, split_sentences

FAKE_TXT = Path(__file__).with_name("fake_lab_rules.txt")


def make_pdf(path: Path, pages: list[str]) -> None:
    """Write a tiny PDF with one line of text per page (no extra libraries needed)."""
    objects = ["<< /Type /Catalog /Pages 2 0 R >>", None]
    kids = []
    font_id = 3
    objects.append("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    for text in pages:
        stream = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET"
        objects.append(f"<< /Length {len(stream)} >>\nstream\n{stream}\nendstream")
        content_id = len(objects)
        objects.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            f"/Resources << /Font << /F1 {font_id} 0 R >> >> /Contents {content_id} 0 R >>"
        )
        kids.append(f"{len(objects)} 0 R")
    objects[1] = f"<< /Type /Pages /Kids [{' '.join(kids)}] /Count {len(kids)} >>"

    out = b"%PDF-1.4\n"
    offsets = []
    for i, obj in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n{obj}\nendobj\n".encode()
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode()
    out += "".join(f"{o:010d} 00000 n \n" for o in offsets).encode()
    out += (
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    )
    path.write_bytes(out)


def test_chunks_are_at_most_size():
    chunks = chunk_text("a" * 1234, size=500, overlap=50)
    assert all(len(c) <= 500 for c in chunks)
    assert len(chunks[0]) == 500


def test_neighbouring_chunks_overlap():
    text = "".join(chr(ord("a") + i % 26) for i in range(1200))
    chunks = chunk_text(text, size=500, overlap=50)
    for left, right in zip(chunks, chunks[1:], strict=False):
        assert left[-50:] == right[:50]


def test_chunks_cover_whole_text():
    text = "".join(str(i % 10) for i in range(1200))
    chunks = chunk_text(text, size=500, overlap=50)
    rebuilt = chunks[0] + "".join(c[50:] for c in chunks[1:])
    assert rebuilt == text


def test_short_and_empty_text():
    assert chunk_text("hello   world\n") == ["hello world"]
    assert chunk_text("   \n ") == []


@pytest.mark.parametrize(("size", "overlap"), [(0, 0), (100, 100), (100, -1)])
def test_bad_settings_raise(size, overlap):
    with pytest.raises(ValueError):
        chunk_text("text", size=size, overlap=overlap)


def test_text_file_keeps_metadata():
    chunks = chunk_file(FAKE_TXT, size=200, overlap=20)
    assert len(chunks) > 1
    assert all(c["source"] == "fake_lab_rules.txt" for c in chunks)
    assert all(c["page"] is None for c in chunks)
    assert [c["chunk_index"] for c in chunks] == list(range(len(chunks)))
    assert "3D printer" in " ".join(c["text"] for c in chunks)


def test_pdf_keeps_page_numbers(tmp_path):
    pdf = tmp_path / "fake.pdf"
    make_pdf(pdf, ["Page one about the fake printer", "Page two about fake sensors"])
    assert [p for p, _ in load_pages(pdf)] == [1, 2]
    chunks = chunk_file(pdf)
    assert [(c["page"], c["source"]) for c in chunks] == [(1, "fake.pdf"), (2, "fake.pdf")]
    assert "sensors" in chunks[1]["text"]


def test_unsupported_file_type(tmp_path):
    bad = tmp_path / "notes.docx"
    bad.write_text("x")
    with pytest.raises(ValueError):
        load_pages(bad)


class FakeCursor:
    def __init__(self):
        self.calls = []

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def execute(self, sql, params=None):
        self.calls.append((sql, params))

    def executemany(self, sql, rows):
        self.calls.append((sql, list(rows)))


class FakeConn:
    def __init__(self):
        self.cur = FakeCursor()

    def transaction(self):
        return self.cur  # any context manager works here

    def cursor(self):
        return self.cur


def test_ingest_replaces_old_chunks_and_stores_vectors(monkeypatch):
    monkeypatch.setattr(
        "rag.embed.embed_documents", lambda texts: [[0.1] * config.EMBED_DIMENSIONS for _ in texts]
    )
    conn = FakeConn()
    count = ingest_file(FAKE_TXT, conn)

    (delete_sql, delete_params), (insert_sql, rows) = conn.cur.calls
    assert "DELETE FROM rag_chunks" in delete_sql
    assert delete_params == ("fake_lab_rules.txt",)
    assert "INSERT INTO rag_chunks" in insert_sql
    assert len(rows) == count > 0
    source, page, index, text, vector = rows[0]
    assert (source, page, index) == ("fake_lab_rules.txt", None, 0)
    assert len(vector) == config.EMBED_DIMENSIONS


# --- Sentence-aware chunking (fake Japanese lab rules) ---

FAKE_JA = (
    "研究室のミーティングは毎週月曜日の10時から始まります。"
    "遅れる場合は先生にメールしてください。"
    "3Dプリンターを使う前に、必ず予約表に名前を書いてください。"
)


def test_split_sentences_japanese():
    assert split_sentences(FAKE_JA) == [
        "研究室のミーティングは毎週月曜日の10時から始まります。",
        "遅れる場合は先生にメールしてください。",
        "3Dプリンターを使う前に、必ず予約表に名前を書いてください。",
    ]


def test_split_sentences_english_keeps_decimals():
    assert split_sentences("The fee is 3.5 yen. Bring a pen!\n\nNew part") == [
        "The fee is 3.5 yen.",
        "Bring a pen!",
        "New part",
    ]


def test_chunks_end_on_whole_sentences():
    chunks = chunk_text(FAKE_JA, size=60, overlap=5)
    assert len(chunks) == 2
    assert all(c.endswith("。") for c in chunks)
    assert all(len(c) <= 60 for c in chunks)


def test_next_chunk_starts_with_last_sentence():
    first, second = chunk_text(FAKE_JA, size=60, overlap=5)
    assert first.endswith("遅れる場合は先生にメールしてください。")
    assert second.startswith("遅れる場合は先生にメールしてください。")


def test_very_long_sentence_is_hard_cut():
    long_sentence = "あ" * 130 + "。"
    chunks = chunk_text(long_sentence, size=50, overlap=10)
    assert len(chunks) > 1
    assert all(len(c) <= 50 for c in chunks)


def test_split_sentences_japanese_question():
    assert split_sentences("予約は必要ですか？はい、必要です。") == [
        "予約は必要ですか？",
        "はい、必要です。",
    ]
