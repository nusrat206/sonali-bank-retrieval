"""
STEP 2: chunks -> embeddings -> ChromaDB
----------------------------------------
Reads data/chunks/chunks.jsonl, turns every chunk into a vector and saves
everything to ChromaDB (storage/chroma_db/).

The old database is deleted and rebuilt every time, so there are never
duplicate or out-of-date chunks. Run it again whenever the PDFs change.

Run:
    python step2_build_database.py
"""

from src import settings
from src.embedding_model import get_embedding_model
from src.vector_database import load_chunks, rebuild_database


def main():
    chunks = load_chunks()
    print(f"Loaded {len(chunks)} chunks from {settings.CHUNKS_FILE}")

    print(f"Loading embedding model: {settings.EMBEDDING_MODEL_NAME}")
    print("(first time it downloads the model, please wait)")
    embedder = get_embedding_model()

    count = rebuild_database(chunks, embedder)
    print(f"\nDone: {count} chunks stored in {settings.CHROMA_DB_FOLDER}")
    print("Next: python step3_test_search.py")


if __name__ == "__main__":
    main()
