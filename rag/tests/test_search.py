import pytest

from rag import config, embed
from rag.search import search


class FakeCursor:
    def __init__(self, rows):
        self.rows = rows
        self.params = None

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def execute(self, sql, params):
        self.params = params

    def fetchall(self):
        return self.rows


class FakeConn:
    def __init__(self, rows):
        self.cur = FakeCursor(rows)

    def cursor(self):
        return self.cur


@pytest.fixture
def fake_embedding(monkeypatch):
    monkeypatch.setattr("rag.search.embed_query", lambda q: [0.5] * config.EMBED_DIMENSIONS)


def test_search_returns_agreed_format(fake_embedding):
    conn = FakeConn(
        [
            ("The fake lab is open from 9:00.", "fake_lab_rules.txt", None, 0.91234),
            ("Book the 3D printer.", "fake.pdf", 2, 0.5),
        ]
    )
    results = search("When is the lab open?", k=2, conn=conn)

    assert results == [
        {
            "text": "The fake lab is open from 9:00.",
            "source": "fake_lab_rules.txt",
            "page": None,
            "score": 0.9123,
        },
        {"text": "Book the 3D printer.", "source": "fake.pdf", "page": 2, "score": 0.5},
    ]
    assert conn.cur.params[2] == 2  # k is passed as the LIMIT


def test_empty_question_returns_nothing(fake_embedding):
    assert search("   ", conn=FakeConn([])) == []


def test_bad_k_raises(fake_embedding):
    with pytest.raises(ValueError):
        search("question", k=0, conn=FakeConn([]))


def test_query_and_documents_are_sent_without_prefixes(monkeypatch):
    seen = []

    def fake_embed(texts):
        seen.extend(texts)
        return [[0.0] * config.EMBED_DIMENSIONS for _ in texts]

    monkeypatch.setattr(embed, "_embed", fake_embed)
    embed.embed_query("lab hours?")
    embed.embed_documents(["chunk", "研究室の規則"])
    assert seen == ["lab hours?", "chunk", "研究室の規則"]
