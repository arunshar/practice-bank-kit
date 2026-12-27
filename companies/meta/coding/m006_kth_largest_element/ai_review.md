# m006 AI review card

**Task:** Given an unsorted list of integers and a position `k` that counts from 1, return the value at that position when the list is ordered from largest to smallest. The module also covers the variants: an in-place version without a heap, the k-th smallest, a version that counts each different value once, a one-pass version for generators, a version whose running time is linear in the worst case, and a class that reports the k-th largest as values arrive. Read `question.md` for the full statement, the assumptions and the error rules.

**The code:** An AI assistant produced `ai_candidate.py`. It has the same public functions and class as the exercise. Its docstrings state what the assistant claims about results and complexity.

**Your job (30 minutes):**

1. Read `ai_candidate.py` and compare it with the contract in `question.md`.
2. Find the problems. Check correctness, edge cases and the stated complexity.
3. Prove each problem with a failing input, the output that the code gives and the output that you expected.
4. Fix each problem with the smallest change that you can defend.
5. Say which tests were missing or too weak, and write at least one of them.

Talk while you work, as you would with an interviewer. Read the code and form your own list before you run the tests. A passing test suite does not prove that the code is right.

**Commands:** Run these from the root of the bank.

- `practicebank test m006 --target candidate` runs the candidate against the tests.
- `git checkout -- coding/m006_kth_largest_element/ai_candidate.py` restores the original candidate once the card is committed.

Open `ai_review_answers.md` only after you finish.
