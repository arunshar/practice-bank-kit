# u013 AI review card

**Task:** Turn a tree into one string and rebuild an equal tree from that string alone. The code covers binary trees and N-ary trees. It also covers four variants: nested brackets, JSON requests, a row-by-row list and text values. Read `question.md` for the full statement, including its assumptions about legal values, bad data and deep trees.

**The code:** An AI assistant produced `ai_candidate.py` from that statement. It has the same public functions as `solution.py`. Treat it as a pull request that you must approve or fix.

**Your job in 30 minutes:**

1. Read `ai_candidate.py` against the statement before you run anything.
2. Find the problems.
3. Prove each problem with a small failing input and the expected output.
4. Fix each problem with the smallest change that you can defend.
5. Say which tests were missing, and write them.

Talk aloud while you work, because the interviewer wants to hear how you check code that you did not write. A green test run is not proof that the code is right.

**Commands:** Run these from the root of the bank.

```text
practicebank test u013 --target candidate
git checkout -- coding/u013_tree_serialization/ai_candidate.py
```

The first command runs the candidate against the tests. The second command restores the original candidate once this card is committed, so you can practice again.

Do not open `ai_review_answers.md`, `solution.md` or `solution.py` until you finish.
