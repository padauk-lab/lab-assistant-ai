-- Table for RAG chunks. Created automatically by `python -m rag.ingest`, or run by hand:
--   psql "$DATABASE_URL" -f rag/schema.sql
-- vector(768) matches nomic-embed-text. Changing the embedding model to one with a
-- different size means dropping this table and ingesting again.
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS rag_chunks (
    id          BIGSERIAL PRIMARY KEY,
    source      TEXT NOT NULL,
    page        INTEGER,
    chunk_index INTEGER NOT NULL,
    text        TEXT NOT NULL,
    embedding   vector(768) NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS rag_chunks_embedding_idx
    ON rag_chunks USING hnsw (embedding vector_cosine_ops);

CREATE INDEX IF NOT EXISTS rag_chunks_source_idx ON rag_chunks (source);
