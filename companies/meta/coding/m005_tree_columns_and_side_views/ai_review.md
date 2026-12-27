# m005 AI review card

**Task:** A binary tree holds integers. The root is in column 0, a left child is one column to the left, and a right child is one column to the right. The code must return the values of each column from left to right. Inside a column, higher rows come first, and nodes in the same row keep their left-to-right order. The code must also return the right side view, which is the last node of every level. The other functions give a second method for each part, a variant that sorts values inside a shared cell, and a variant that returns the left view and the right view together. Read [question.md](question.md) for the full statement, the constraints and the assumptions.

**Situation:** An AI assistant produced [ai_candidate.py](ai_candidate.py) from that statement. Nobody has reviewed it yet. You decide whether it can ship.

**Your job in 30 minutes:**

1. Read the code and say what each function does before you run anything.
2. Find the problems. Compare each function with the full statement in `question.md`.
3. Prove each problem with a failing input. Write down the expected output and the output that the code gives.
4. Fix each problem in `ai_candidate.py` with the smallest change that you can defend.
5. Say which tests were missing, and write them.

**Commands:** Run these from the root of the bank.

```bash
# run the candidate against the tests
practicebank test m005 --target candidate

# restore the original candidate once the card is committed
git checkout -- coding/m005_tree_columns_and_side_views/ai_candidate.py
```

**Rules:** Do not open `solution.py`, `solution.md` or `ai_review_answers.md` before you finish. Passing the tests does not prove that the code is correct, so keep reading after they pass.
