# w010 AI review card

**Task:** One worker runs a string of tasks, and each character is a task type. After a task runs, the next task of the same type must wait for a cooldown. The code must give the start times and the total time when the order is fixed. It must also give the smallest total time when the order is free, and one order that reaches it. The cooldown can run from the end or from the start of the earlier task. The full statement, the limits and the assumptions are in `question.md`.

**The code:** An AI assistant produced `ai_candidate.py` from that statement. It has the same public functions as the reference solution. Treat it as a pull request that you must approve or send back.

**Your job in 30 minutes:**

1. Read the code and say in your own words what each function does.
2. Find the problems. Check the results, the edge cases and the running time against `question.md`.
3. Prove each problem with a failing input, the output that you get and the output that you expect.
4. Fix each problem in `ai_candidate.py` with the smallest change that you can defend.
5. Say which tests were missing, and write them.

Do not open `solution.py`, `solution.md` or `ai_review_answers.md` before you finish. Try to read the code before you run the tests, because the interviewer wants to hear your reasoning.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```
practicebank test w010 --target candidate
```

Restore the original candidate once the card is committed:

```
git checkout -- coding/w010_task_cooldown_runtime/ai_candidate.py
```
