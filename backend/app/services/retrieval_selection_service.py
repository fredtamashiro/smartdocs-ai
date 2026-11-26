"""Candidate selection rules for vector retrieval."""

from typing import Any


def deduplication_key(metadata: dict[str, Any]) -> tuple[Any, Any]:
    """Prefer a real chunk index, including zero; use page only when absent."""
    chunk_index = metadata.get("chunk_index")
    return (
        metadata.get("document_id"),
        chunk_index if chunk_index is not None else metadata.get("page"),
    )


def add_candidate(
    candidates_by_key: dict[tuple[Any, Any], dict[str, Any]],
    chunk: dict[str, Any],
    query: str,
    document_id: str | None,
) -> tuple[tuple[Any, Any], bool]:
    """Normalize a chunk and keep the lowest-distance candidate for its key."""
    chunk_index = chunk.get("chunk_index")
    metadata = {
        **chunk.get("metadata", {}),
        "document_id": document_id or chunk.get("metadata", {}).get("document_id"),
        "page": chunk.get("page") or chunk.get("metadata", {}).get("page"),
        "chunk_index": (
            chunk_index if chunk_index is not None
            else chunk.get("metadata", {}).get("chunk_index")
        ),
    }
    preview_text = (
        chunk.get("metadata", {}).get("summary") or chunk.get("content", "")
    )[:1000]
    key = deduplication_key(metadata)
    existing = candidates_by_key.get(key)
    if existing is not None and chunk["score"] >= existing["score"]:
        return key, False

    candidates_by_key[key] = {
        "content": chunk["content"],
        "retrieval_content": (
            chunk.get("embedding_content")
            or chunk.get("retrieval_content")
            or chunk["content"]
        ),
        "metadata": metadata,
        "score": chunk["score"],
        "title": chunk.get("metadata", {}).get("title"),
        "summary": chunk.get("metadata", {}).get("summary"),
        "preview_for_grader": preview_text,
        "matched_query": query,
    }
    return key, True
