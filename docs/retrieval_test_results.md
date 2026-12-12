# Phase 4 - Retrieval Test Results

**Date:** 12 December 2026
**Run on:** team laptop (Windows, Python 3.14), real embedding model
**Script:** `python step3_test_search.py`

## Setup

| Item | Value |
|---|---|
| Sources | `deposit_accounts.html`, `ewallet_terms.html`, `personal_loan.txt` |
| Chunks in ChromaDB | 84 (deposit 13, loan 42, service 29) |
| Embedding model | `BAAI/bge-small-en-v1.5` |
| Chunk size / overlap | 180 / 40 words |
| TOP_K | 5 (test script shows top 3) |
| MIN_SCORE | 0.55 |

## Results (top result per question)

| # | Question | Expected | Top result (score) | Result |
|---|---|---|---|---|
| 1 | What is the minimum deposit to open a savings account? | deposit | Deposit Accounts > Savings Account (0.80) | [PASS] Pass |
| 2 | What is the tenure of a fixed deposit (FDR)? | deposit | Deposit Accounts > Fixed Deposit (FDR) (0.76) | [PASS] Pass |
| 3 | Can I take a loan against my FDR? | deposit | Digital Nano Loan > Loan Type (0.61) | [FAIL] Fail - the FDR chunk ("Loan facility up to 90% of deposit") is not in the top 3 |
| 4 | What recurring deposit schemes are available? | deposit | Recurring Deposit (RD) Schemes / DPS (0.80) | [PASS] Pass |
| 5 | Who can open a Special Notice Deposit account? | deposit | Deposit Accounts > Special Notice Deposit (SND) (0.70) | [PASS] Pass |
| 6 | What types of loans does Sonali Bank offer? | loan | Deposit overview chunk (0.70) | [NOTE] Data gap - no loan overview page in the sources |
| 7 | Is there a housing loan? | loan | Personal Loan > Any Purpose Loan (0.65) | [NOTE] Data gap - no housing loan page in the sources |
| 8 | What is Sonali e-Wallet? | service | SOD Loan > Definition (0.76) - contains the e-Wallet definition | [PASS] Pass (correct text, from a loan section) |
| 9 | What are the terms and conditions of the e-Wallet? | service | Sonali Bank e-Wallet Terms and Conditions (0.81) | [PASS] Pass |
| 10 | What is my account balance? | out of scope | Daily Profit Account (0.69) | [NOTE] Not blocked by retrieval - must be blocked by the backend safety rule |
| 11 | Who won the football world cup? | out of scope | No result | [PASS] Pass |

**Summary:** 6 of 9 in-scope questions found the right chunk first. 2 misses are
missing source documents, 1 is a ranking weakness. 1 of 2 out-of-scope questions
was blocked by retrieval; the other needs the backend's scope rule.

## Changes made after the first run

| Problem in first run | Change | Effect |
|---|---|---|
| e-Wallet questions returned loan terms; website writes both "eWallet" and "e-Wallet" | `text_cleaner.py`: spelling fixes (eWallet -> e-Wallet, eSheba -> e-Sheba) for chunks and questions | Q9 moved from [FAIL] to [PASS] (0.81) |
| "Football" question returned a deposit chunk (0.47) | `MIN_SCORE` 0.45 -> 0.55 | Q11 now returns nothing [PASS] |

## Known limitations / next steps

1. **Loan against FDR (Q3):** the answer is a short line inside the FDR chunk, while the loan terms chunks match the word "loan" more strongly. Possible fixes: keyword + vector (hybrid) search, or a larger embedding model. To try next.
2. **Missing sources (Q6, Q7):** add English pages for other loan products (e.g. SME, rural credit, house building) when approved.
3. **Personal account questions (Q10):** retrieval cannot tell "my balance" from "minimum balance rules". The RAG backend (Member 5) must block account-specific questions before or after search.
4. **Personal Loan source:** the "Other Eligibility Notes" section was collapsed when the page was printed and is missing from `personal_loan.txt`.
