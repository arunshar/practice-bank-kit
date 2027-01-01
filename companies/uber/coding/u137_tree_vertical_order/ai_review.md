# u137 AI review card

**Task:** A binary tree holds integers. The root is in column 0, a left child is one column to the left, and a right child is one column to the right. The code must return the values of each column from left to right. Inside a column, higher rows come first. Nodes that share a row and a column are ordered by value, smallest first. A second function must give the same answer by a different method. A third function covers the variant in which such nodes keep their left-to-right order. Read [question.md](question.md) for the full statement, the constraints and the assumptions.

**Situation:** An AI assistant produced [ai_candidate.py](ai_candidate.py) from that statement. Nobody has reviewed it yet. You decide whether it can ship.

**Your job in 30 minutes:**

1. Read the code and say what each function does before you run anything.
2. Find the problems. Compare each function with the full statement in `question.md`.
3. Prove each problem with a failing input. Write down the expected output and the output that the code gives.
4. Fix each problem in `ai_candidate.py` with the smallest change that you can defend.
5. Name the test that catches each problem, and say why the source example alone does not.

**Commands:** Run these from the root of the bank.

```bash
# run the candidate against the tests
practicebank test u137 --target candidate

# restore the original candidate once the card is committed
git checkout -- coding/u137_tree_vertical_order/ai_candidate.py
```

**Rules:** Do not open `solution.py`, `solution.md` or `ai_review_answers.md` before you finish. Read the code first and run the tests second, because the interviewer grades how you review.
