"""
text_cleaner.py
---------------
Cleans the text that comes out of a PDF:
  * removes Bangla lines (the chatbot is English only)
  * removes browser print headers/footers (date, URL, "1/3" page numbers)
  * removes lines that repeat on most pages (headers/footers, menus)
  * fixes extra spaces
Numbers, amounts, dates inside sentences and conditions are NOT removed.
"""

import re
from collections import Counter

# Bangla Unicode block
BANGLA_CHARS = re.compile(r"[ঀ-৿]")

# Lines added by "Ctrl+P -> Save as PDF" in a browser
NOISE_LINE_PATTERNS = [
    re.compile(r"^\s*\d+\s*/\s*\d+\s*$"),                       # "1/3"
    re.compile(r"^\s*https?://\S+(\s+\d+\s*/\s*\d+)?\s*$"),     # "https://... 1/3"
    re.compile(r"^\s*\d{1,2}/\d{1,2}/\d{2,4},?\s+\d{1,2}:\d{2}(\s*[AP]M)?\b.*$", re.I),  # "12/12/26, 2:05 PM Title"
    re.compile(r"^\s*page\s+\d+(\s+of\s+\d+)?\s*$", re.I),      # "Page 2 of 5"
]


def is_bangla_line(line):
    """True if the line contains any Bangla letters."""
    return bool(BANGLA_CHARS.search(line))


def is_noise_line(line):
    return any(pattern.match(line) for pattern in NOISE_LINE_PATTERNS)


def find_repeated_lines(pages, min_share=0.6):
    """
    Lines that appear on most pages (e.g. website menu, header, footer).
    Only used when the PDF has 3 or more pages.
    """
    if len(pages) < 3:
        return set()

    counter = Counter()
    for page in pages:
        unique_lines = {line.strip() for line in page["text"].splitlines() if line.strip()}
        counter.update(unique_lines)

    limit = max(2, int(len(pages) * min_share))
    # Long lines are real content even if repeated; only short lines are treated as headers
    return {line for line, count in counter.items() if count >= limit and len(line.split()) <= 12}


# Same word written in different ways on the website -> one spelling,
# so the search treats them as the same word
SPELLING_FIXES = [
    (re.compile(r"\b[eE]-?[wW]allet\b"), "e-Wallet"),   # eWallet / e-wallet -> e-Wallet
    (re.compile(r"\b[eE]-?[sS]heba\b"), "e-Sheba"),     # eSheba / e-sheba  -> e-Sheba
]


def clean_line(line):
    line = line.replace("\u00a0", " ")          # non-breaking space
    for pattern, replacement in SPELLING_FIXES:
        line = pattern.sub(replacement, line)
    line = re.sub(r"[ \t]+", " ", line)          # many spaces -> one
    return line.strip()


def clean_pages(pages):
    """
    Input/Output: [{"page": 1, "text": "..."}]
    Returns cleaned pages, plus a small report of what was removed.
    """
    repeated = find_repeated_lines(pages)
    report = {"bangla_lines": 0, "noise_lines": 0, "repeated_lines": 0}

    cleaned_pages = []
    for page in pages:
        kept = []
        for raw_line in page["text"].splitlines():
            line = clean_line(raw_line)
            if not line:
                kept.append("")  # keep blank lines: they mark paragraph breaks
                continue
            if is_bangla_line(line):
                report["bangla_lines"] += 1
                continue
            if is_noise_line(line):
                report["noise_lines"] += 1
                continue
            if line in repeated:
                report["repeated_lines"] += 1
                continue
            kept.append(line)

        text = "\n".join(kept)
        text = re.sub(r"\n{3,}", "\n\n", text).strip()
        cleaned_pages.append({"page": page["page"], "text": text})

    return cleaned_pages, report
