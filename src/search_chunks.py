"""
search_chunks.py
----------------
THE MAIN FUNCTION OF PHASE 4.  Member 5 (RAG backend) calls this.

    from src.search_chunks import search_chunks

    results = search_chunks("How can I open an FDR account?")

Returns a list (best match first). Each item:
    {
        "text":       "chunk text ...",
        "source":     "Deposit Accounts & Recurring Deposit Schemes",
        "category":   "deposit",
        "section":    "Deposit Accounts > Fixed Deposit (FDR)",
        "page_start": 1,
        "page_end":   1,
        "url":        "https://www.sonalibank.com.bd/...",
        "chunk_id":   "deposit_accounts_c004",
        "score":      0.71          # 1.0 = same meaning, 0 = unrelated
    }

An EMPTY list means "nothing relevant found" -> Member 5 should use the
fallback answer ("information not available, please contact the bank").

If the database is missing, SearchNotReadyError is raised.
"""

from src import settings
from src.vector_database import open_collection


class SearchNotReadyError(RuntimeError):
    """The ChromaDB database has not been built (run step2_build_database.py)."""


def search_chunks(question, top_k=None, category=None, min_score=None,
                  embedder=None, db_folder=None, collection_name=None):
    """
    question:  the user's question (English)
    top_k:     max number of chunks to return (default settings.TOP_K)
    category:  optional filter: "deposit", "loan", "service" or "general"
    min_score: drop chunks below this score (default settings.MIN_SCORE)
    embedder / db_folder / collection_name: only needed for tests
    """
    question = (question or "").strip()
    if not question:
        return []

    top_k = top_k or settings.TOP_K
    min_score = settings.MIN_SCORE if min_score is None else min_score

    if category is not None and category not in settings.CATEGORIES:
        raise ValueError(f"category must be one of {settings.CATEGORIES}")

    try:
        collection = open_collection(db_folder, collection_name)
    except RuntimeError as error:
        raise SearchNotReadyError(str(error)) from error

    if collection.count() == 0:
        return []

    if embedder is None:
        from src.embedding_model import get_embedding_model
        embedder = get_embedding_model()

    # Warn if the database was built with a different model (results would be wrong)
    built_with = (collection.metadata or {}).get("embedding_model")
    current = getattr(embedder, "model_name", None)
    if built_with and current and built_with != current:
        raise SearchNotReadyError(
            f"Database was built with '{built_with}' but search uses '{current}'. "
            "Run step2_build_database.py again."
        )

    response = collection.query(
        query_embeddings=[embedder.embed_question(question)],
        n_results=min(top_k, collection.count()),
        where={"category": category} if category else None,
        include=["documents", "metadatas", "distances"],
    )

    results = []
    for chunk_id, text, meta, distance in zip(
        response["ids"][0], response["documents"][0],
        response["metadatas"][0], response["distances"][0],
    ):
        score = round(1.0 - float(distance), 4)   # cosine distance -> similarity
        if score < min_score:
            continue
        results.append({
            "text": text,
            "source": meta.get("source", ""),
            "category": meta.get("category", ""),
            "section": meta.get("section", ""),
            "page_start": meta.get("page_start"),
            "page_end": meta.get("page_end"),
            "url": meta.get("url", ""),
            "chunk_id": chunk_id,
            "score": score,
        })
    return results
