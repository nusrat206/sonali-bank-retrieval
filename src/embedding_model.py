"""
embedding_model.py
------------------
Turns text into vectors (lists of numbers) so that text with similar
meaning gets similar vectors.

Model: BAAI/bge-small-en-v1.5 (English, small, runs on a normal laptop CPU).
The first run downloads the model (~130 MB) from Hugging Face; later runs
use the saved copy.
"""

from functools import lru_cache

from src import settings


class EmbeddingModel:
    def __init__(self, model_name=None):
        # Imported here so other files (and tests) work without loading torch
        from sentence_transformers import SentenceTransformer

        self.model_name = model_name or settings.EMBEDDING_MODEL_NAME
        self._model = SentenceTransformer(self.model_name)

    def embed_chunks(self, texts):
        """Vectors for many chunk texts (used when building the database)."""
        vectors = self._model.encode(
            list(texts),
            batch_size=settings.EMBEDDING_BATCH_SIZE,
            normalize_embeddings=True,
            show_progress_bar=len(texts) > 50,
        )
        return vectors.tolist()

    def embed_question(self, question):
        """Vector for one user question (used when searching)."""
        vector = self._model.encode(
            settings.QUERY_PREFIX + question,
            normalize_embeddings=True,
        )
        return vector.tolist()


@lru_cache(maxsize=1)
def get_embedding_model():
    """Load the model once and reuse it (loading is slow)."""
    return EmbeddingModel()
