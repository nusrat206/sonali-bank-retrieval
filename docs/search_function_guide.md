# Search Function Guide (for Member 5 – RAG Backend)

Phase 4 gives one function: **`search_chunks()`**. Use it to get the bank
text that answers the user's question, then pass that text to the LLM.

## How to call

```python
from src.search_chunks import search_chunks, SearchNotReadyError

results = search_chunks("How can I open an FDR account?")
```

Optional arguments:

| Argument    | Default             | Meaning                                         |
|-------------|---------------------|-------------------------------------------------|
| `top_k`     | 5 (`settings.TOP_K`) | Max chunks to return                            |
| `category`  | `None` (all)        | `"deposit"`, `"loan"`, `"service"`, `"general"` |
| `min_score` | 0.45 (`settings.MIN_SCORE`) | Drop weak matches                        |

## What you get back

A list, best match first:

```python
[
  {
    "text": "Fixed Deposit (FDR): Tenure: 3, 6, 12 months and above ...",
    "source": "Deposit Accounts & Recurring Deposit Schemes",
    "category": "deposit",
    "section": "Deposit Accounts > Fixed Deposit (FDR)",
    "page_start": 1,
    "page_end": 1,
    "url": "https://www.sonalibank.com.bd/deposit-scheme/deposit-rd-accounts.php",
    "chunk_id": "deposit_accounts_c004",
    "score": 0.71
  },
  ...
]
```

## What the backend should do

| Situation                         | What happens                  | Backend action                                   |
|-----------------------------------|-------------------------------|--------------------------------------------------|
| Relevant text found               | List with 1–5 items           | Put the `text` items in the prompt; show `source` + `section` as the reference |
| Nothing relevant / out of scope   | Empty list `[]`               | Use the fallback answer ("information not available, please contact Sonali Bank") |
| Empty question                    | Empty list `[]`               | Ask the user to type a question                  |
| Database not built                | `SearchNotReadyError` raised  | Show a technical error message                   |

## Notes

* `section` is the heading the chunk came from. Web pages have no real page numbers (`page_start` is 1), so show `section` to the user.
* Questions must be in **English** (the knowledge base is English only).
* The first call loads the embedding model (a few seconds); later calls are fast.
* Branch/ATM questions are **not** in ChromaDB. They go to the SQLite location lookup (Phase 8).
