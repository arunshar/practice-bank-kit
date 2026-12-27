# u097 AI review card

**Task:** You go up `n` floors. You ride an elevator for `m` floors and walk the other `n - m` floors. Each elevator floor gives energy `e1` and takes time `t1`. Each stair floor takes `ceil(c / E)` time, where `E` is your current energy, and then uses `e2` energy. The code must return the smallest difference between elevator time and stair time over all valid choices of `m`. The full statement, the validity rules, the rounding-down variant and both follow-ups are in `question.md`.

**The code:** An AI assistant produced `ai_candidate.py`. It offers the same functions as the reference solution.

**Your job (30 minutes):**

1. Read the code.
2. Find the problems.
3. Prove each one with a failing input and the expected output.
4. Fix it.
5. Say which tests were missing.

**Commands:** Run these from the root of the bank.

```
practicebank test u097 --target candidate
git checkout -- coding/u097_elevator_stairs_balance/ai_candidate.py
```

The first command runs the candidate against the tests. The second command restores the candidate, and it works once the card is committed.

Do not open `ai_review_answers.md`, `solution.py` or `solution.md` until you are done.
