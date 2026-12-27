# d005 AI review card

**Task:** A neighborhood map is a grid of DashMarts (`d`), obstacles (`x`) and open floor (`.`). For every cell, the code must return the smallest number of up, down, left or right steps to any DashMart. A second function answers a list of `(row, column)` locations under the same contract. The contract also covers cells with no route, two rules for the value of an obstacle cell, and the inputs that must raise `ValueError`. Read `question.md` for the full statement and the assumptions.

**Setup:** An AI assistant produced `ai_candidate.py` from that prompt. It has the same public API as the reference. Treat it as a pull request that you must approve or reject.

**Your job in 30 minutes:**

1. Read the code against the contract in `question.md` before you run anything.
2. Find the problems.
3. Prove each problem with a failing input, the output you got, and the expected output.
4. Fix each problem in `ai_candidate.py` with the smallest change that is correct.
5. Say which tests were missing, and write them.

Talk aloud as you work. The interviewer wants to hear how you decide what to trust and what to check. Do not open `ai_review_answers.md`, `solution.py` or `solution.md` until you finish.

**Commands:** Run these from the root of the bank.

```text
practicebank test d005 --target candidate
git checkout -- coding/d005_nearest_dashmart/ai_candidate.py
```

The first command runs the candidate against the tests. The second command restores the original candidate once the card is committed, and it discards your edits.
