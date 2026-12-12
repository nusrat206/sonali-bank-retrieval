"""
text_chunker.py
---------------
Splits cleaned text into chunks (small pieces) for the database.

How it works:
  * The text is split into lines (bullet points, sentences, table rows).
  * Lines are added to a chunk until it reaches CHUNK_SIZE_WORDS.
  * The last few lines (up to CHUNK_OVERLAP_WORDS) are repeated at the start
    of the next chunk, so an answer is not cut in half between two chunks.
  * A line is never cut in the middle, unless one line alone is longer
    than CHUNK_SIZE_WORDS.
  * Headings (lines starting with "#1 " / "#2 ", added by html_reader) start
    a new chunk, and every chunk remembers its section, e.g.
        "Deposit Accounts > Fixed Deposit (FDR)"
    The section name is also written at the top of the chunk text, which
    helps the search find it.
  * Every chunk remembers which page(s) it came from.
"""

from src import settings


def _split_long_line(line, max_words):
    words = line.split()
    return [" ".join(words[i:i + max_words]) for i in range(0, len(words), max_words)]


def _units(cleaned_pages, max_words):
    """
    Turn pages into units: {"text", "page", "section", "main_heading", "new_section"}.
    """
    units = []
    main_heading, sub_heading = "", ""
    new_section = False

    for page in cleaned_pages:
        for line in page["text"].splitlines():
            line = line.strip()
            if not line:
                continue
            if line.startswith("#1 "):
                main_heading, sub_heading, new_section = line[3:].strip(), "", True
                continue
            if line.startswith("#2 "):
                sub_heading, new_section = line[3:].strip(), True
                continue

            section = " > ".join(h for h in (main_heading, sub_heading) if h)
            parts = _split_long_line(line, max_words) if len(line.split()) > max_words else [line]
            for part in parts:
                units.append({"text": part, "page": page["page"], "section": section,
                              "main_heading": main_heading, "new_section": new_section})
                new_section = False
    return units


def _category_for(main_heading, default_category):
    """A section whose main heading talks about a loan is a 'loan' chunk."""
    heading = main_heading.lower()
    for keyword, category in settings.SECTION_CATEGORY_KEYWORDS.items():
        if keyword in heading:
            return category
    return default_category


def make_chunks(cleaned_pages, source_info,
                chunk_size=None, overlap=None, min_words=None):
    """
    cleaned_pages: [{"page": 1, "text": "..."}]
    source_info:   {"source": ..., "category": ..., "url": ..., "file_name": ...}

    Returns a list of chunk dicts:
      {"chunk_id", "text", "source", "category", "section", "url", "file_name",
       "page_start", "page_end", "word_count"}
    """
    chunk_size = chunk_size or settings.CHUNK_SIZE_WORDS
    overlap = settings.CHUNK_OVERLAP_WORDS if overlap is None else overlap
    min_words = settings.MIN_CHUNK_WORDS if min_words is None else min_words
    if overlap >= chunk_size:
        raise ValueError("CHUNK_OVERLAP_WORDS must be smaller than CHUNK_SIZE_WORDS")

    units = _units(cleaned_pages, chunk_size)
    file_stem = source_info["file_name"].rsplit(".", 1)[0]

    chunks = []
    current, current_words = [], 0
    last_saved_texts = []

    def save(unit_list):
        nonlocal last_saved_texts
        texts = [u["text"] for u in unit_list]
        body = "\n".join(texts)
        if texts == last_saved_texts[-len(texts):]:
            return                      # only overlap that is already saved
        section = unit_list[-1]["section"]
        text = f"[{section}]\n{body}" if section else body
        if len(text.split()) < min_words:
            return
        pages = [u["page"] for u in unit_list]
        chunks.append({
            "chunk_id": f"{file_stem}_c{len(chunks) + 1:03d}",
            "text": text,
            "source": source_info["source"],
            "category": _category_for(unit_list[-1]["main_heading"], source_info["category"]),
            "section": section,
            "url": source_info.get("url", ""),
            "file_name": source_info["file_name"],
            "page_start": min(pages),
            "page_end": max(pages),
            "word_count": len(text.split()),
        })
        last_saved_texts = texts

    for unit in units:
        unit_words = len(unit["text"].split())

        # A new heading starts a new chunk (no overlap across sections)
        if unit["new_section"] and current:
            save(current)
            current, current_words = [], 0

        elif current and current_words + unit_words > chunk_size:
            save(current)
            carry, carry_words = [], 0
            for previous in reversed(current):
                w = len(previous["text"].split())
                if carry_words + w > overlap:
                    break
                carry.insert(0, previous)
                carry_words += w
            current, current_words = carry, carry_words

        current.append(unit)
        current_words += unit_words

    if current:
        save(current)

    return chunks
