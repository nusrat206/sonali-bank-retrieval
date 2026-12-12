"""
STEP 1: documents -> clean text -> chunks
-----------------------------------------
Reads every PDF (.pdf) and saved web page (.html) in data/sources/,
cleans the text (removes Bangla lines, menus, headers, footers) and saves
the chunks to data/chunks/chunks.jsonl.

Run:
    python step1_make_chunks.py

Then open data/chunks/chunks.jsonl and check a few chunks by eye.
"""

import json
import sys

from src import settings
from src.pdf_reader import read_pdf_pages, load_source_register, get_source_info
from src.html_reader import read_html_pages
from src.text_cleaner import clean_pages
from src.text_chunker import make_chunks


def read_document(path):
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return read_pdf_pages(path)
    if suffix == ".txt":
        # Clean text file. Headings can be marked with "#1 " (main) and "#2 " (sub)
        return [{"page": 1, "text": path.read_text(encoding="utf-8")}]
    return read_html_pages(path)


def main():
    files = sorted(p for p in settings.SOURCES_FOLDER.iterdir()
                   if p.suffix.lower() in settings.SUPPORTED_FILE_TYPES)
    if not files:
        print(f"No documents found in {settings.SOURCES_FOLDER}. "
              "Put the bank PDFs / saved web pages there first.")
        sys.exit(1)

    register = load_source_register()
    all_chunks = []

    for path in files:
        print(f"\nReading {path.name}")
        source_info = get_source_info(path, register)

        pages = read_document(path)
        cleaned, report = clean_pages(pages)
        chunks = make_chunks(cleaned, source_info)

        words = sum(len(p["text"].split()) for p in cleaned)
        by_category = {}
        for c in chunks:
            by_category[c["category"]] = by_category.get(c["category"], 0) + 1
        print(f"  pages: {len(pages)} | English words kept: {words} | chunks: {len(chunks)} {by_category}")
        print(f"  removed -> Bangla lines: {report['bangla_lines']}, "
              f"header/footer lines: {report['noise_lines'] + report['repeated_lines']}")
        if words == 0:
            print("  ! No text found. The file may be a scanned/image PDF (e.g. some browser \"Save as PDF\" pages)\n"
                  "    or fully in Bangla. Save the page as .html or copy its text into a .txt file instead.")

        all_chunks.extend(chunks)

    settings.CHUNKS_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(settings.CHUNKS_FILE, "w", encoding="utf-8") as f:
        for chunk in all_chunks:
            f.write(json.dumps(chunk, ensure_ascii=False) + "\n")

    print(f"\nDone: {len(all_chunks)} chunks saved to {settings.CHUNKS_FILE}")
    print("Next: python step2_build_database.py")


if __name__ == "__main__":
    main()
