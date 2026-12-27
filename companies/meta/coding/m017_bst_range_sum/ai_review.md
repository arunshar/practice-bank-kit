# m017 AI review card

**Task:** Given the root of a binary search tree and two integers `low` and `high`, return the total of all node values between them, with both ends included. The module also covers the variants: the average of the values in the range, and a class that reads a fixed tree once and then answers many range questions without reading it again. Read `question.md` for the full statement, the limits and the assumptions.

**The code:** An AI assistant produced `ai_candidate.py`. It has the same public functions and classes as the exercise. Its docstrings state what the assistant claims about the results.

**Your job (30 minutes):**

1. Read `ai_candidate.py` and compare it with the contract in `question.md`.
2. Find the problems. Check correctness, edge cases and the amount of work.
3. Prove each problem with a failing input, the output that the code gives and the output that you expected.
4. Fix each problem with the smallest change that you can defend.
5. Say which tests were missing or too weak, and write at least one of them.

Talk while you work, as you would with an interviewer. Read the code and form your own list before you run the tests. A passing test suite does not prove that the code is right.

**Commands:** Run these from the root of the bank.

- `practicebank test m017 --target candidate` runs the candidate against the tests.
- `git checkout -- coding/m017_bst_range_sum/ai_candidate.py` restores the original candidate once the card is committed.

Open `ai_review_answers.md` only after you finish.
