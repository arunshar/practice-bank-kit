# m031 AI review card

**Task:** Given an unsorted list of integers, find how many members the longest group of consecutive integers has. The members may sit anywhere in the list. The module also covers the variants: two functions that return the longest run, as its first and last value or as a list of members, a class that reports the longest length as values arrive, and a function for runs whose members must appear from left to right. Read `question.md` for the full statement, the assumptions and the error rules.

**The code:** An AI assistant produced `ai_candidate.py`. It has the same public functions and class as the exercise. Its docstrings state what the assistant claims about results and complexity.

**Your job (30 minutes):**

1. Read `ai_candidate.py` and compare it with the contract in `question.md`.
2. Find the problems. Check correctness, edge cases and the stated complexity.
3. Prove each problem with a failing input, the output that the code gives and the output that you expected.
4. Fix each problem with the smallest change that you can defend.
5. For each problem, name the test that fails, and write one more test that would catch it from a different input.

Talk while you work, as you would with an interviewer. Read the code and form your own list before you run the tests. A passing test suite does not prove that the code is right.

**Commands:** Run these from the root of the bank.

- `practicebank test m031 --target candidate` runs the candidate against the tests.
- `git checkout -- coding/m031_longest_consecutive_run/ai_candidate.py` restores the original candidate once the card is committed.

Open `ai_review_answers.md` only after you finish.
