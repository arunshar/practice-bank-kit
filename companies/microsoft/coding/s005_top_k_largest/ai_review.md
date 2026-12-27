# s005 AI review card

**Task:** The code must pick the `k` best items from a list in three forms. The first form keeps the `k` largest integers in their original order. The second form ranks stores by score, distance and an open flag that has three possible readings. The third form returns the `k` largest integers from largest to smallest. Four variants change the tie rule, the duplicate rule or the time bound. The full statement, with the examples, variants and assumptions, is in `question.md`.

**The code:** An AI assistant produced `ai_candidate.py`. It has the same public functions and the same `Store` type as the task asks for. Nobody has reviewed it yet.

**Your job:** You have 30 minutes. Work through these steps and talk aloud as you go.

1. Read the code before you run anything, and say what each part should guarantee.
2. Find the problems.
3. Prove each one with a small failing input, the output you get and the output you expect.
4. Fix each one with the smallest change that is correct, and run the tests again.
5. Say which tests were missing, and write them.

**Commands:** Run these from the root of the bank.

```bash
# Run the candidate against the tests.
practicebank test s005 --target candidate

# Restore the original candidate once the card is committed.
git checkout -- coding/s005_top_k_largest/ai_candidate.py
```

**Rules:** Do not open `solution.py`, `solution.md` or `ai_review_answers.md` until you finish. A green test run does not prove that the code is correct, so keep checking the code against the statement and its own docstrings.
