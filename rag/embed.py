"""Turn text into vectors with a local Ollama embedding model."""

from collections.abc import Sequence

import ollama

from rag import config

# nomic-embed-text works best with these task prefixes.
DOCUMENT_PREFIX = "search_document: "
QUERY_PREFIX = "search_query: "


def _embed(texts: Sequence[str]) -> list[list[float]]:
    if not texts:
        return []
    client = ollama.Client(host=config.ollama_host())
    try:
        response = client.embed(model=config.embed_model(), input=list(texts))
    except ConnectionError as exc:
        raise RuntimeError(
            f"Cannot reach Ollama at {config.ollama_host()}. Is it running? (`ollama serve`)"
        ) from exc
    except ollama.ResponseError as exc:
        raise RuntimeError(
            f"Ollama error: {exc.error}. Did you run `ollama pull {config.embed_model()}`?"
        ) from exc
    vectors = [list(v) for v in response.embeddings]
    for v in vectors:
        if len(v) != config.EMBED_DIMENSIONS:
            raise RuntimeError(
                f"Embedding has {len(v)} dimensions, but rag_chunks expects "
                f"{config.EMBED_DIMENSIONS}. Use nomic-embed-text or update rag/schema.sql."
            )
    return vectors


def embed_documents(texts: Sequence[str]) -> list[list[float]]:
    """Embed chunks before storing them."""
    return _embed([DOCUMENT_PREFIX + t for t in texts])


def embed_query(question: str) -> list[float]:
    """Embed a search question."""
    return _embed([QUERY_PREFIX + question])[0]
