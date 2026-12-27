# a027 AI review card

**Task:** The program answers rank questions about a product catalog. The main function returns the `k`th-largest value, where equal values each take their own rank. The file also holds the variants and follow-ups: a sorting baseline, a stream that reports the answer after each new value, the most frequent values, a rank among distinct values, the IDs of the best products, a version that reorders the list in place, and a version for integers that are reread from disk. Read `question.md` for the full statement. Its "Assumptions" section settles the points that the question leaves open, and it is the contract for this review.

**Situation:** An AI assistant produced `ai_candidate.py` from that statement. The code is not ready to merge, and you are the reviewer.

**Your job in 30 minutes:**

1. Read the code before you run anything, and compare it with the contract.
2. Find the problems.
3. Prove each problem with a small failing input, the output that the code gives, and the output that the contract expects.
4. Fix each problem in `ai_candidate.py` with the smallest change that works.
5. Say which tests were missing, and write at least one of them.

Speak your reasoning aloud as you would in the interview. Treat a passing test suite as evidence only for the cases that it covers.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```bash
practicebank test a027 --target candidate
```

Restore the original candidate, once the card is committed:

```bash
git checkout -- coding/a027_catalog_kth_largest/ai_candidate.py
```

**Reading the output:** The rank tests loop over several functions with a generator. When one check fails, the output can also show `GeneratorExit` entries. They are a side effect of the test helper, so look for the `AssertionError` entries.

Do not open `ai_review_answers.md`, `solution.py` or `solution.md` before you finish.
