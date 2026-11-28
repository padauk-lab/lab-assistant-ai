"""Settings for the RAG module, read from environment variables (loaded from .env)."""

import os

from dotenv import load_dotenv

load_dotenv()

DEFAULT_EMBED_MODEL = "nomic-embed-text"
EMBED_DIMENSIONS = 768  # must match vector(768) in rag/schema.sql


def database_url() -> str:
    url = os.environ.get("DATABASE_URL", "").strip()
    if not url:
        raise RuntimeError(
            "DATABASE_URL is not set. Copy .env.example to .env and fill it in "
            "(local: start the database with `docker compose up db`)."
        )
    return url


def ollama_host() -> str:
    return os.environ.get("OLLAMA_HOST", "").strip() or "http://localhost:11434"


def embed_model() -> str:
    return os.environ.get("OLLAMA_EMBED_MODEL", "").strip() or DEFAULT_EMBED_MODEL
