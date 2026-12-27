# l011 AI review card

**Task:** A robot stands in a grid that nobody shows you. You learn about the grid only by calling the robot's methods. The code must return a shortest list of moves from a start cell to a target cell, or an empty list when no route exists. It must also cover a robot that turns, a guided search that uses the target position, and a robot that cannot jump. The full statement, the variants and the assumptions are in [question.md](question.md).

**What you have:** An AI assistant produced `ai_candidate.py` from that statement. It has the same public functions as the reference solution. Treat it as a pull request that you must review before it ships.

**Your job in 30 minutes:**

1. Read `question.md`, and then read the code before you run anything.
2. Find the problems. Check the results, the stated assumptions, the robot rules and the cost.
3. Prove each problem with a failing input, the output that you expect and the output that you get.
4. Fix each problem with the smallest change that works.
5. Say which tests were missing, and write at least one of them.

**Commands:** Run these from the root of the bank.

```
practicebank test l011 --target candidate
git checkout -- coding/l011_robot_unknown_grid/ai_candidate.py
```

The first command runs the candidate against the tests in `test_solution.py`. The second command restores the original candidate once the card is committed, so you can practice again.

**Advice:** Talk aloud while you read, as you would in the interview. A passing test suite is evidence, but it is not proof that the code meets the statement. Open `ai_review_answers.md` only after you finish.
