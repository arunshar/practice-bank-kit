# u005 AI review card

**Task:** A website reports customer visits one at a time. The class must record each visit and, at any moment, name the earliest customer among those who have come exactly once. Read `question.md` for the full statement, which also covers the integer queue, the version for many threads, the version that survives a restart, and deletion.

**Situation:** An AI assistant produced `ai_candidate.py` as its answer to the whole prompt, including the variant and the follow-ups. A teammate wants to merge it. You are the reviewer.

**Your job (30 minutes):**

1. Read the code before you run anything, and compare it with every rule in `question.md`.
2. Find the problems.
3. Prove each problem with a failing input. Write down the output you get and the output you expect.
4. Fix each problem in `ai_candidate.py` with the smallest change that is right.
5. Say which tests were missing from `test_solution.py`, and write them.

Talk while you work, as you would in the interview. Do not open `solution.py`, `solution.md` or `ai_review_answers.md` before you finish.

**Commands:** Run these from the root of the bank.

```
practicebank test u005 --target candidate
git checkout -- coding/u005_first_one_time_visitor/ai_candidate.py
```

The first command runs the candidate against the tests. The second one restores the original candidate, and it works once the card is committed.
