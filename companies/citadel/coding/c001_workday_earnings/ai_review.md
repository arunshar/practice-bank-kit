# c001 AI review card

**Task:** A plan for `n` days is a string of `1` (workday) and `0` (day off). Each workday pays a wage, and it also pays a bonus when the day before it is a workday. You may turn at most `k` days off into workdays, and you want the largest total pay. The module also reads test input as text, returns one best plan, answers every `k` at once, and handles a different wage for each day. The full statement, the limits and the assumptions are in `question.md`.

**The code:** An AI assistant produced `ai_candidate.py`. It has the same public functions as the reference solution. Treat it as a pull request that you must approve or fix.

**Your job in 30 minutes:**

1. Read `question.md`, and then read `ai_candidate.py` from top to bottom.
2. Find the problems.
3. Prove each problem with a failing input, the output that the code gives, and the output that is expected.
4. Fix each problem with the smallest change that you can defend.
5. Say which tests were missing, and write them.

Talk aloud while you read, as you would in the interview. Do not open `solution.py`, `solution.md` or `ai_review_answers.md` before you finish.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```
practicebank test c001 --target candidate
```

Restore the original candidate after you edit it. This works once the card is committed:

```
git checkout -- coding/c001_workday_earnings/ai_candidate.py
```
