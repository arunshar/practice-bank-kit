# u003 AI review card

**Task:** A board holds robots (`O`), empty cells (`E`) and blockers (`X`), and the area outside the board also acts as a blocker. The code must return every robot whose distances to the nearest blocker on the left, top, bottom and right equal a query of four integers. The file also covers the variants: the uncounted blocker cell, robots that block the view, many queries on one board, and a sparse board. Read `question.md` for the full statement, the variants and the assumptions.

**Setup:** An AI assistant produced `ai_candidate.py` in this folder. It has the same public functions as the reference solution: `matching_robots`, `RobotLocator` and `matching_robots_sparse`. Treat it as a pull request that you must approve or fix.

**Your job in 30 minutes:**

1. Read the code and explain aloud what each part does.
2. Find the problems.
3. Prove each problem with a failing input, the output of the code and the expected output.
4. Fix each problem with a small change, and run the tests again.
5. Say which tests were missing, and write them.

Keep `solution.py` and `ai_review_answers.md` closed until you finish.

**Commands:** Run these from the root of the bank.

```bash
# Run the AI candidate against the tests.
practicebank test u003 --target candidate

# Restore the original AI candidate, once this card is committed.
git checkout -- coding/u003_robot_by_blocker_distances/ai_candidate.py
```
