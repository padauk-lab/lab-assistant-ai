# rag/

Retrieval: turns school guidelines, policies, timetables and library PDFs into searchable chunks.

**Owner:** Agent Engineering (LMHP, SWYH)

## How it works

1. **Ingest** (`ingest.py`): reads a `.pdf`, `.txt` or `.md` file page by page and splits each page
   into sentences (at `。！？`, at `.!?` followed by a space, and at blank lines). Whole sentences
   are packed into chunks of up to 500 characters, and each chunk starts with the last sentence of
   the previous one, so no chunk ends mid-sentence. A sentence longer than 500 characters (for
   example a table) is cut every 500 characters with 50 characters of overlap. Each chunk keeps its
   source file name and page number.
2. **Embed** (`embed.py`): turns each chunk into a 1024-number vector with the local Ollama model
   **`bge-m3`**. Nothing leaves your machine.
3. **Store** (`db.py`, `schema.sql`): saves chunks, metadata and vectors in the `rag_chunks` table
   (Postgres + pgvector). The table and the `vector` extension are created automatically.
4. **Search** (`search.py`): embeds the question and returns the closest chunks by cosine
   similarity.

### Why bge-m3

Our school PDFs are in Japanese, but lab questions are usually asked in English. `bge-m3` is
multilingual and places text with the same meaning close together across languages, so an English
question can find the right Japanese chunk. It needs no task prefixes, runs locally in Ollama
(about 1.2 GB), and gives 1024-dimension vectors, which is what `schema.sql` expects.
Changing to a model with a different size means dropping the table and ingesting again (see
below).

## Setup (once)

```bash
uv sync                          # installs the rag libraries too
ollama pull bge-m3               # the embedding model
docker compose up -d db          # local Postgres with pgvector
```

In `.env`:

```
DATABASE_URL=postgresql://lab:change_me_local_only@localhost:5432/lab_assistant
OLLAMA_HOST=http://localhost:11434
OLLAMA_EMBED_MODEL=              # empty means bge-m3
```

Use the same password as `POSTGRES_PASSWORD` in your `.env`.

## Ingest documents

Put real school files in `rag/data/`. That folder is in `rag/.gitignore`, so they are never
committed (the repo is public).

```bash
uv run python -m rag.ingest rag/data/lab-guidelines.pdf rag/data/timetable.pdf
```

Ingesting the same file again replaces its old chunks, so it is safe to re-run.

### Switching embedding models (for example from the old 768-size table)

The vector size is fixed in the table, so after changing models drop the table and ingest again.
The next ingest recreates it from `schema.sql`:

```bash
docker compose exec db psql -U lab -d lab_assistant -c "DROP TABLE IF EXISTS rag_chunks;"
uv run python -m rag.ingest rag/data/*.pdf
```

## Search

From the terminal:

```bash
uv run python -m rag.search "When is the weekly lab meeting?" -k 5
```

From Python (this is what the chat in `llm/` calls):

```python
from rag.search import search

results = search("When is the weekly lab meeting?", k=5)
```

### Output format

A list of dicts, best match first:

```python
[
    {
        "text": "4. The weekly lab meeting is every Monday at 10:00 ...",
        "source": "lab-guidelines.pdf",  # file name only
        "page": 3,  # int, starts at 1; None for .txt/.md files
        "score": 0.82,  # cosine similarity, higher is better (about 0 to 1)
    },
]
```

An empty list means the question was empty or nothing is ingested yet. If Ollama or the database
is not reachable, `search()` raises a `RuntimeError` or a `psycopg` error with a clear message.

## Tests

```bash
uv run pytest rag
```

The tests use a tiny fake file (`tests/fake_lab_rules.txt`) and a PDF built on the fly, and mock
the embedding model and the database, so they need neither Ollama nor Docker.
