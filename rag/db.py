"""Postgres + pgvector connection for the rag_chunks table."""

from pathlib import Path

import psycopg
from pgvector.psycopg import register_vector

from rag import config

SCHEMA_FILE = Path(__file__).with_name("schema.sql")


def connect() -> psycopg.Connection:
    """Open a connection, making sure the pgvector extension and table exist."""
    conn = psycopg.connect(config.database_url())
    conn.execute(SCHEMA_FILE.read_text())
    conn.commit()
    register_vector(conn)
    return conn
