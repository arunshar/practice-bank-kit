# c010 AI review card

**Task:** Build an in-memory scheduler that always runs the most urgent active task and lets a caller cancel a task before it runs. The file has three classes. `TaskScheduler` is the base version, `StrictTaskScheduler` gives a better limit on each single call, and `CallScheduler` stores functions with their arguments and runs them under a chosen policy. The full statement, with all rules and assumptions, is in `question.md`.

**Situation:** An AI assistant produced `ai_candidate.py` from that statement. The code looks finished, and nobody has reviewed it yet. Treat it as a pull request that you must approve or repair.

**Your job in 30 minutes:**

1. Read `question.md` and then read `ai_candidate.py` from top to bottom. Explain each class out loud as you go.
2. Find the problems. Check the behavior, the edge cases and the stated complexity against the statement.
3. Prove each problem with a small failing input, the output that the code gives and the output that the statement requires.
4. Fix each problem in `ai_candidate.py` with the smallest change that is correct.
5. Say which tests were missing, and write at least one of them.

**Rules:** Do not open `solution.py`, `solution.md` or `ai_review_answers.md` before you finish. Read the code before you run the tests, because the reading is what the round measures. A green test run does not prove that the code is correct.

**Commands:** Run these from the root of the bank.

```bash
# Run the candidate against the tests.
practicebank test c010 --target candidate

# Restore the original candidate once the card is committed.
git checkout -- coding/c010_priority_task_scheduler/ai_candidate.py
```
