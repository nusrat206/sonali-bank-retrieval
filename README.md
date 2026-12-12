# Sonali Bank AI Chatbot – Phase 4: Knowledge Base & Search

This part turns Sonali Bank documents (PDFs or saved web pages) into a searchable knowledge base.
When a user asks a question, it finds the most relevant pieces of bank text.

```
PDF/HTML -> clean text  ->  chunks  ->  embeddings  ->  ChromaDB  ->  search_chunks()
        (step 1)                    (step 2)                     (used by Member 5)
```

Scope: English only. Deposit, Loan and Service information.
(Branch/ATM locations are handled separately in SQLite, Phase 8.)

## Folder structure

```
sonali-bank-retrieval/
├── step1_make_chunks.py        # STEP 1: PDFs / web pages -> chunks.jsonl
├── step2_build_database.py     # STEP 2: chunks -> ChromaDB
├── step3_test_search.py        # STEP 3: try sample questions
├── src/
│   ├── settings.py             # all settings (model, chunk size, paths)
│   ├── pdf_reader.py           # reads PDF pages + source register
│   ├── html_reader.py          # reads saved web pages (keeps headings & tables)
│   ├── text_cleaner.py         # removes Bangla lines, headers, footers
│   ├── text_chunker.py         # splits text into chunks (with section names)
│   ├── embedding_model.py      # text -> vector (bge-small-en-v1.5)
│   ├── vector_database.py      # saves/opens ChromaDB
│   └── search_chunks.py        # MAIN FUNCTION for Member 5
├── data/
│   ├── sources/                # put the bank PDFs / saved web pages here
│   ├── chunks/                 # chunks.jsonl is created here
│   └── source_register.csv     # title, category, link of every PDF
├── storage/chroma_db/          # database (generated, not in GitHub)
├── tests/test_phase4.py        # automatic tests
└── docs/search_function_guide.md   # how Member 5 uses search_chunks()
```

## Setup (first time)

Python 3.10 – 3.12 recommended.

```bash
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # Mac/Linux
pip install -r requirements.txt
```

## Run

1. Put the documents in `data/sources/` with these names
   (or add your file names to `data/source_register.csv`):
   * `deposit_accounts.html`  (already included)
   * `ewallet_terms.html`     (already included)
   * `personal_loan.html`     (save https://www.sonalibank.com.bd/loan-and-advances/personal-loan.php
     with Ctrl+S -> "Webpage, HTML only")
2. Run the three steps:

```bash
python step1_make_chunks.py
python step2_build_database.py
python step3_test_search.py
```

Ask your own question:

```bash
python step3_test_search.py "What is the minimum balance for a savings account?"
```

## Adding or changing documents

1. Put the new PDF or saved web page (.html) in `data/sources/`.
2. Add a line for it in `data/source_register.csv` (file name, title, category, link, date).
3. Run step 1 and step 2 again. The database is rebuilt from scratch,
   so there are no duplicate or old chunks.

## Tests

```bash
pytest -q
```

## Settings you may tune (`src/settings.py`)

| Setting              | Default                 | Effect                                   |
|----------------------|-------------------------|------------------------------------------|
| `CHUNK_SIZE_WORDS`   | 180                     | Bigger = more context per chunk          |
| `CHUNK_OVERLAP_WORDS`| 40                      | Words repeated between chunks            |
| `TOP_K`              | 5                       | Chunks returned per question             |
| `MIN_SCORE`          | 0.45                    | Higher = stricter, fewer weak matches    |
| `EMBEDDING_MODEL_NAME` | BAAI/bge-small-en-v1.5 | Embedding model (rebuild DB if changed) |

## Limitations

* English only: Bangla lines are removed during cleaning.
* Scanned (image) PDFs have no text; they would need OCR (not included).
* Information is only as current as the documents; check dates in the source register.
* Web pages have no page numbers: their chunks use the section name instead
  (e.g. `Deposit Accounts > Fixed Deposit (FDR)`).
