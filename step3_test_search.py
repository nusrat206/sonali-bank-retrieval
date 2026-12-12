"""
STEP 3: test the search with sample questions
---------------------------------------------
Asks a list of sample questions and prints the best chunks for each,
so you can check by eye whether the right text is found.

Run:
    python step3_test_search.py                       # all sample questions
    python step3_test_search.py "What is SND account?"  # your own question
"""

import sys

from src.search_chunks import search_chunks

# (question, expected category) - edit/add questions here
SAMPLE_QUESTIONS = [
    ("What is the minimum deposit to open a savings account?", "deposit"),
    ("What is the tenure of a fixed deposit (FDR)?", "deposit"),
    ("Can I take a loan against my FDR?", "deposit"),
    ("What recurring deposit schemes are available?", "deposit"),
    ("Who can open a Special Notice Deposit account?", "deposit"),
    ("What types of loans does Sonali Bank offer?", "loan"),
    ("Is there a housing loan?", "loan"),
    ("What is Sonali e-Wallet?", "service"),
    ("What are the terms and conditions of the e-Wallet?", "service"),
    # Out of scope: should return nothing or low scores
    ("What is my account balance?", None),
    ("Who won the football world cup?", None),
]


def show(question, expected=None):
    print("=" * 80)
    print(f"Q: {question}" + (f"   [expected: {expected}]" if expected else "   [out of scope]"))
    results = search_chunks(question, top_k=3)
    if not results:
        print("   -> no relevant chunk found (fallback would be used)")
        return
    for rank, r in enumerate(results, start=1):
        preview = r["text"].replace("\n", " ")[:160]
        print(f"   {rank}. score={r['score']:.2f} | {r['category']} | "
              f"{r['source']} > {r['section'] or 'p.' + str(r['page_start'])}")
        print(f"      {preview}...")


def main():
    if len(sys.argv) > 1:
        show(" ".join(sys.argv[1:]))
        return
    for question, expected in SAMPLE_QUESTIONS:
        show(question, expected)


if __name__ == "__main__":
    main()
