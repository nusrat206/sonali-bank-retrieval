"""
pdf_reader.py
-------------
Reads a PDF page by page and returns the text of each page.
Also reads the source register (data/source_register.csv), which tells us
the title, category and official link of every PDF.
"""

import csv
from pathlib import Path

from pypdf import PdfReader

from src import settings


def read_pdf_pages(pdf_path):
    """Return a list like [{"page": 1, "text": "..."}, {"page": 2, ...}]."""
    pdf_path = Path(pdf_path)
    reader = PdfReader(str(pdf_path))

    pages = []
    for page_number, page in enumerate(reader.pages, start=1):
        try:
            text = page.extract_text() or ""
        except Exception as error:  # a broken page should not stop the whole PDF
            print(f"  ! Could not read page {page_number} of {pdf_path.name}: {error}")
            text = ""
        pages.append({"page": page_number, "text": text})
    return pages


def load_source_register(register_file=None):
    """
    Read source_register.csv and return a dict keyed by file name:
        {"deposit_accounts.pdf": {"title": ..., "category": ..., "url": ..., ...}}
    """
    register_file = Path(register_file or settings.SOURCE_REGISTER_FILE)
    if not register_file.exists():
        return {}

    register = {}
    with open(register_file, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            file_name = (row.get("file_name") or "").strip()
            if file_name:
                register[file_name] = {k: (v or "").strip() for k, v in row.items()}
    return register


def get_source_info(pdf_path, register):
    """Find title/category/url for a document. Falls back to safe defaults."""
    pdf_path = Path(pdf_path)
    info = register.get(pdf_path.name, {})

    category = info.get("category", "general").lower()
    if category not in settings.CATEGORIES:
        print(f"  ! Unknown category '{category}' for {pdf_path.name}; using 'general'")
        category = "general"

    if not info:
        print(f"  ! {pdf_path.name} is not in source_register.csv; using file name as title")

    return {
        "source": info.get("title") or pdf_path.stem.replace("_", " ").title(),
        "category": category,
        "url": info.get("url", ""),
        "file_name": pdf_path.name,
    }
