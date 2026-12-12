"""
Tests for Phase 4. Run:  pytest -q

These tests use a small fake embedding model (word counting), so they run
fast and do not download anything. The real model is used by step2/step3.
"""

import hashlib
import json
import math
import re

import pytest

from src.text_cleaner import clean_pages
from src.text_chunker import make_chunks
from src.pdf_reader import read_pdf_pages, get_source_info
from src.vector_database import rebuild_database, load_chunks
from src.search_chunks import search_chunks, SearchNotReadyError


class FakeEmbedder:
    """Bag-of-words vectors: texts sharing words get similar vectors."""
    model_name = "fake-test-model"
    dim = 512

    def _vector(self, text):
        v = [0.0] * self.dim
        for word in re.findall(r"[a-z0-9]+", text.lower()):
            index = int(hashlib.md5(word.encode()).hexdigest(), 16) % self.dim
            v[index] += 1.0
        norm = math.sqrt(sum(x * x for x in v)) or 1.0
        return [x / norm for x in v]

    def embed_chunks(self, texts):
        return [self._vector(t) for t in texts]

    def embed_question(self, question):
        return self._vector(question)


SOURCE = {"source": "Test Deposit Guide", "category": "deposit",
          "url": "https://example.test", "file_name": "deposit_guide.pdf"}


# ---------------------------------------------------------------- cleaner
def test_cleaner_removes_bangla_and_browser_noise_but_keeps_numbers():
    pages = [{"page": 1, "text": (
        "12/12/26, 2:05 PM Sonali Bank\n"
        "Minimum initial deposit: BDT 1,000.\n"
        "সুদের হার ৫%\n"
        "https://www.sonalibank.com.bd/savings.php 1/3\n"
    )}]
    cleaned, report = clean_pages(pages)
    text = cleaned[0]["text"]
    assert "BDT 1,000" in text
    assert "সুদের" not in text
    assert "https://" not in text and "2:05 PM" not in text
    assert report["bangla_lines"] == 1


def test_cleaner_removes_lines_repeated_on_every_page():
    pages = [{"page": i, "text": f"Home About Contact\nUnique content number {i} here."}
             for i in range(1, 5)]
    cleaned, _ = clean_pages(pages)
    assert all("Home About Contact" not in p["text"] for p in cleaned)
    assert "Unique content number 3" in cleaned[2]["text"]


# ---------------------------------------------------------------- chunker
def test_chunks_have_size_limit_overlap_and_metadata():
    lines = [f"Line {i} explains a deposit rule with some extra words." for i in range(60)]
    pages = [{"page": 1, "text": "\n".join(lines[:30])},
             {"page": 2, "text": "\n".join(lines[30:])}]
    chunks = make_chunks(pages, SOURCE, chunk_size=60, overlap=20, min_words=5)

    assert len(chunks) > 3
    assert all(c["word_count"] <= 60 for c in chunks)
    assert len({c["chunk_id"] for c in chunks}) == len(chunks)          # unique ids
    assert chunks[0]["page_start"] == 1 and chunks[-1]["page_end"] == 2
    # overlap: last line of chunk 1 appears in chunk 2
    assert chunks[0]["text"].splitlines()[-1] in chunks[1]["text"]
    for field in ("source", "category", "url", "file_name"):
        assert chunks[0][field] == SOURCE[field]


def test_chunker_rejects_bad_overlap():
    with pytest.raises(ValueError):
        make_chunks([{"page": 1, "text": "a b c"}], SOURCE, chunk_size=10, overlap=10)


# ---------------------------------------------------------------- full pipeline
def _make_pdf(path):
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas

    c = canvas.Canvas(str(path), pagesize=A4)
    page1 = ["Savings Account", "Minimum initial deposit: BDT 1,000.",
             "Joint account allowed. Cheque book and Debit Card available."]
    page2 = ["Fixed Deposit (FDR)", "Tenure: 3, 6, 12 months and above.",
             "Loan facility up to 90% of deposit against FDR."]
    for page in (page1, page2):
        y = 800
        for line in page:
            c.drawString(50, y, line)
            y -= 20
        c.showPage()
    c.save()


@pytest.fixture
def built_db(tmp_path):
    pdf = tmp_path / "deposit_guide.pdf"
    _make_pdf(pdf)
    pages = read_pdf_pages(pdf)
    cleaned, _ = clean_pages(pages)
    chunks = make_chunks(cleaned, get_source_info(pdf, {
        "deposit_guide.pdf": {"title": "Test Deposit Guide", "category": "deposit",
                              "url": "https://example.test"}}),
        chunk_size=15, overlap=0, min_words=3)

    chunks_file = tmp_path / "chunks.jsonl"
    chunks_file.write_text("\n".join(json.dumps(c) for c in chunks), encoding="utf-8")
    chunks = load_chunks(chunks_file)

    db = tmp_path / "db"
    rebuild_database(chunks, FakeEmbedder(), db_folder=db, collection_name="test")
    return db, len(chunks)


def _search(db, question, **kw):
    return search_chunks(question, embedder=FakeEmbedder(), db_folder=db,
                         collection_name="test", min_score=kw.pop("min_score", 0.1), **kw)


def test_search_finds_the_right_chunk_with_page_number(built_db):
    db, _ = built_db
    # (the fake model only matches words, so the question uses the same words)
    results = _search(db, "What is the tenure in months?")
    assert results, "expected at least one result"
    best = results[0]
    assert "Tenure" in best["text"]
    assert best["page_start"] == 2
    assert best["source"] == "Test Deposit Guide"
    assert set(best) == {"text", "source", "category", "section", "page_start", "page_end",
                         "url", "chunk_id", "score"}


def test_rebuild_does_not_create_duplicates(built_db, tmp_path):
    db, count = built_db
    chunks = []
    # rebuilding twice must keep the same number of chunks
    from src.vector_database import open_collection
    before = open_collection(db, "test").count()
    stored = open_collection(db, "test").get()
    for cid, text, meta in zip(stored["ids"], stored["documents"], stored["metadatas"]):
        chunks.append({"chunk_id": cid, "text": text, **meta})
    rebuild_database(chunks, FakeEmbedder(), db_folder=db, collection_name="test")
    assert open_collection(db, "test").count() == before == count


def test_empty_question_and_out_of_scope(built_db):
    db, _ = built_db
    assert _search(db, "   ") == []
    assert _search(db, "football world cup winner", min_score=0.3) == []


def test_category_filter(built_db):
    db, _ = built_db
    assert _search(db, "loan against FDR", category="loan") == []
    assert _search(db, "loan against FDR", category="deposit")


def test_missing_database_raises_clear_error(tmp_path):
    with pytest.raises(SearchNotReadyError):
        search_chunks("FDR", embedder=FakeEmbedder(), db_folder=tmp_path / "none",
                      collection_name="missing")


# ---------------------------------------------------------------- HTML pages
SAMPLE_HTML = """<html><head><title>x</title><style>.a{}</style></head><body>
<nav><a href="#">Home</a><a href="#">Menu</a></nav>
<h2>Deposit Accounts</h2>
<h3><button>Fixed Deposit (FDR)</button></h3>
<ul><li>Tenure: 3, 6, 12 months and above.</li>
<li>Loan facility up to 90%
of deposit.</li></ul>
<strong>Interest Rate:</strong> <a href="https://example.test/rates.pdf">click here</a>
<table><thead><tr><th>Sl. No.</th><th>Name</th><th>Interest Rate</th></tr></thead>
<tbody><tr><td>1</td><td>Sonali Deposit Scheme</td><td>6.50%</td></tr></tbody></table>
<div style="text-align:center"><b>Terms and Conditions for Digital Nano Loan</b></div>
<h3>Eligibility</h3><ul><li>Pensioners whose pension money is deposited in this bank.</li></ul>
<script>var x = 1;</script>
</body></html>"""


def test_html_reader_sections_tables_links_and_loan_category(tmp_path):
    from src.html_reader import read_html_pages

    page = tmp_path / "sample.html"
    page.write_text(SAMPLE_HTML, encoding="utf-8")
    cleaned, _ = clean_pages(read_html_pages(page))
    text = cleaned[0]["text"]

    assert "Home" not in text and "var x" not in text           # menu and script removed
    assert "Loan facility up to 90% of deposit." in text         # source line break joined
    assert "Interest Rate: see https://example.test/rates.pdf" in text
    assert "Name: Sonali Deposit Scheme; Interest Rate: 6.50%" in text

    source = {"source": "Sample", "category": "deposit", "url": "", "file_name": "sample.html"}
    chunks = make_chunks(cleaned, source, min_words=3)
    fdr = next(c for c in chunks if "Tenure" in c["text"])
    assert fdr["section"] == "Deposit Accounts > Fixed Deposit (FDR)"
    assert fdr["text"].startswith("[Deposit Accounts > Fixed Deposit (FDR)]")
    assert fdr["category"] == "deposit"
    nano = next(c for c in chunks if "Pensioners" in c["text"])
    assert nano["category"] == "loan"                              # loan heading -> loan
    assert nano["section"] == "Terms and Conditions for Digital Nano Loan > Eligibility"
