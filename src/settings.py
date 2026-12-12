"""
settings.py
-----------
All Phase 4 settings in ONE place.
Change values here (or with environment variables) instead of inside other files.
"""

import os
from pathlib import Path

# Project root folder (the folder that contains "src")
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# ---------------------------------------------------------------------------
# Folders and files
# ---------------------------------------------------------------------------
# Put the bank documents here: PDFs (.pdf), saved web pages (.html) or clean text (.txt)
SOURCES_FOLDER = Path(os.getenv("SOURCES_FOLDER", PROJECT_ROOT / "data" / "sources"))
SUPPORTED_FILE_TYPES = (".pdf", ".html", ".htm", ".txt")

# List of documents with title, category and official link
SOURCE_REGISTER_FILE = Path(
    os.getenv("SOURCE_REGISTER_FILE", PROJECT_ROOT / "data" / "source_register.csv")
)

# Step 1 writes the chunks here (open it to check the chunks by eye)
CHUNKS_FILE = Path(os.getenv("CHUNKS_FILE", PROJECT_ROOT / "data" / "chunks" / "chunks.jsonl"))

# Step 2 builds the ChromaDB database here (generated, not uploaded to GitHub)
CHROMA_DB_FOLDER = Path(os.getenv("CHROMA_DB_FOLDER", PROJECT_ROOT / "storage" / "chroma_db"))
COLLECTION_NAME = os.getenv("COLLECTION_NAME", "sonali_bank_knowledge")

# ---------------------------------------------------------------------------
# Chunking (how big each piece of text is)
# ---------------------------------------------------------------------------
CHUNK_SIZE_WORDS = int(os.getenv("CHUNK_SIZE_WORDS", "180"))    # max words per chunk
CHUNK_OVERLAP_WORDS = int(os.getenv("CHUNK_OVERLAP_WORDS", "40"))  # words repeated in next chunk
MIN_CHUNK_WORDS = int(os.getenv("MIN_CHUNK_WORDS", "5"))         # tinier chunks are dropped

# If a section's main heading contains one of these words, its chunks get
# that category (e.g. the Nano Loan terms inside the e-Wallet page -> "loan")
SECTION_CATEGORY_KEYWORDS = {"loan": "loan", "overdraft": "loan"}

# ---------------------------------------------------------------------------
# Embedding model (English only)
# ---------------------------------------------------------------------------
EMBEDDING_MODEL_NAME = os.getenv("EMBEDDING_MODEL_NAME", "BAAI/bge-small-en-v1.5")

# bge models search better when the QUESTION gets this prefix (chunks do not)
QUERY_PREFIX = os.getenv(
    "QUERY_PREFIX", "Represent this sentence for searching relevant passages: "
)

EMBEDDING_BATCH_SIZE = int(os.getenv("EMBEDDING_BATCH_SIZE", "32"))

# ---------------------------------------------------------------------------
# Search settings
# ---------------------------------------------------------------------------
TOP_K = int(os.getenv("TOP_K", "5"))  # how many chunks to return

# Chunks with a score below this are dropped. Score: 1.0 = same meaning, 0 = unrelated.
MIN_SCORE = float(os.getenv("MIN_SCORE", "0.55"))

# Allowed categories
CATEGORIES = ("deposit", "loan", "service", "general")
