"""Search the ingested documents.

Usage:
    uv run python -m rag.search "When is the lab open?" [-k 5]

Output format of search() (shared with the chat in llm/):
    [
        {
            "text": "chunk text, up to about 500 characters",
            "source": "lab-rules.pdf",   # file name only
            "page": 3,                   # int, starts at 1; None for .txt/.md files
            "score": 0.82,               # cosine similarity, higher is better (about 0 to 1)
        },
        ...
    ]
Results are sorted best first. An empty list means nothing is ingested yet.
"""

import argparse

from rag.embed import embed_query

SEARCH_SQL = """
    SELECT text, source, page, 1 - (embedding <=> %s) AS score
    FROM rag_chunks
    ORDER BY embedding <=> %s
    LIMIT %s
"""


def search(question: str, k: int = 5, conn=None) -> list[dict]:
    """Return the k chunks most similar to the question, best first."""
    if not question.strip():
        return []
    if k <= 0:
        raise ValueError("k must be positive")

    import numpy as np

    vector = np.array(embed_query(question), dtype=np.float32)

    if conn is None:
        from rag.db import connect

        with connect() as own_conn:
            return _run(own_conn, vector, k)
    return _run(conn, vector, k)


def _run(conn, vector, k: int) -> list[dict]:
    with conn.cursor() as cur:
        cur.execute(SEARCH_SQL, (vector, vector, k))
        rows = cur.fetchall()
    return [
        {"text": text, "source": source, "page": page, "score": round(float(score), 4)}
        for text, source, page, score in rows
    ]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Search the ingested documents.")
    parser.add_argument("question")
    parser.add_argument("-k", type=int, default=5, help="number of results (default 5)")
    args = parser.parse_args(argv)

    results = search(args.question, args.k)
    if not results:
        print("No results. Ingest some documents first: uv run python -m rag.ingest <file>")
    for i, r in enumerate(results, start=1):
        page = f", page {r['page']}" if r["page"] is not None else ""
        print(f"\n[{i}] score {r['score']:.3f}  ({r['source']}{page})\n{r['text']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
