"""
vector_database.py
------------------
Saves chunks + their vectors into ChromaDB, and opens the database again.

Rebuild rule (no duplicates, nothing out of date):
  * rebuild_database() deletes the old collection and builds it again
    from chunks.jsonl. Use it whenever PDFs are added, removed or changed.
  * Every chunk has a fixed chunk_id, so the same chunk can never be
    stored twice.
"""

import json
from pathlib import Path

import chromadb

from src import settings


def _client(db_folder=None):
    db_folder = Path(db_folder or settings.CHROMA_DB_FOLDER)
    db_folder.mkdir(parents=True, exist_ok=True)
    return chromadb.PersistentClient(path=str(db_folder))


def load_chunks(chunks_file=None):
    """Read chunks.jsonl (one JSON chunk per line)."""
    chunks_file = Path(chunks_file or settings.CHUNKS_FILE)
    if not chunks_file.exists():
        raise FileNotFoundError(
            f"{chunks_file} not found. Run step1_make_chunks.py first."
        )

    chunks, seen_ids = [], set()
    with open(chunks_file, encoding="utf-8") as f:
        for line_number, line in enumerate(f, start=1):
            line = line.strip()
            if not line:
                continue
            chunk = json.loads(line)
            for field in ("chunk_id", "text", "source", "category"):
                if not chunk.get(field):
                    raise ValueError(f"Line {line_number}: missing '{field}'")
            if chunk["chunk_id"] in seen_ids:
                raise ValueError(f"Line {line_number}: duplicate chunk_id {chunk['chunk_id']}")
            seen_ids.add(chunk["chunk_id"])
            chunks.append(chunk)
    return chunks


def rebuild_database(chunks, embedder, db_folder=None, collection_name=None):
    """Delete the old collection and store all chunks again. Returns the count."""
    collection_name = collection_name or settings.COLLECTION_NAME
    client = _client(db_folder)

    existing = [c.name if hasattr(c, "name") else c for c in client.list_collections()]
    if collection_name in existing:
        client.delete_collection(collection_name)

    collection = client.create_collection(
        name=collection_name,
        metadata={
            "hnsw:space": "cosine",                       # score = cosine similarity
            "embedding_model": getattr(embedder, "model_name", "unknown"),
        },
    )

    batch = settings.EMBEDDING_BATCH_SIZE
    for start in range(0, len(chunks), batch):
        part = chunks[start:start + batch]
        texts = [c["text"] for c in part]
        collection.add(
            ids=[c["chunk_id"] for c in part],
            documents=texts,
            embeddings=embedder.embed_chunks(texts),
            metadatas=[{
                "source": c["source"],
                "category": c["category"],
                "section": c.get("section", ""),
                "url": c.get("url", ""),
                "file_name": c.get("file_name", ""),
                "page_start": int(c.get("page_start", 0)),
                "page_end": int(c.get("page_end", 0)),
            } for c in part],
        )
        print(f"  stored {min(start + batch, len(chunks))}/{len(chunks)} chunks")

    return collection.count()


def open_collection(db_folder=None, collection_name=None):
    """Open the existing collection. Raises an error if it was never built."""
    collection_name = collection_name or settings.COLLECTION_NAME
    client = _client(db_folder)
    try:
        return client.get_collection(collection_name)
    except Exception as error:
        raise RuntimeError(
            f"ChromaDB collection '{collection_name}' not found. "
            "Run step2_build_database.py first."
        ) from error
