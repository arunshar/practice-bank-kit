# c014 AI review card

**Task:** The input is a map from each task name to the names that must be finished first. The code returns every task once, in an order that respects all prerequisites. `solution` and `solution_second_method` must follow the same contract with two different methods. `can_complete_all` says whether a valid order exists, and `find_blocking_loop` returns one circle of tasks when no order works. Read `question.md` for the full statement, the constraints and the assumptions.

**Where the code came from:** An AI assistant produced `ai_candidate.py` from that statement. Nobody has reviewed it yet. Treat it as a pull request that you must approve or repair.

**Your job in 30 minutes:**

1. Read `ai_candidate.py` from top to bottom and say aloud what each function promises.
2. Find the problems. Check the code against every rule in `question.md`, because a passing test does not prove that a rule holds.
3. Prove each problem with a failing input. Write down the output that the code gives and the output that the statement requires.
4. Fix each problem with the smallest change that you can defend.
5. Say which tests were missing, and write at least one of them.

**Commands:** Run these from the root of the bank.

```
practicebank test c014 --target candidate
git checkout -- coding/c014_task_prerequisite_order/ai_candidate.py
```

The first command runs the candidate against the tests. The second command restores the original candidate once the card is committed.

**Rules:** Do not open `solution.py`, `solution.md` or `ai_review_answers.md` before you finish. Try to read the code before you run the tests, because the interviewer wants to hear how you reason about it.
