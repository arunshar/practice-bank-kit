# h012 AI review card

**Task:** Build an in-memory `TaskManager` in four levels. It stores tasks with a name and a priority, searches and ranks them, gives them to users with a quota for a limited time, and reports completed and overdue work. The file also holds `TaskQuerySystem`, the variant in which whole tasks expire and a caller can ask how many tasks a user held at a past time. The full statement, with the assumptions this bank uses, is in [question.md](question.md).

**Situation:** An AI assistant produced `ai_candidate.py` from that statement. The code has the same public classes and methods as the reference solution. Nobody has reviewed it yet.

**Your job (30 minutes):**

1. Read `ai_candidate.py` against the rules in `question.md`. Do this before you run anything.
2. Find the problems.
3. Prove each problem with a short failing input. State the output that you get and the output that the rules require.
4. Fix each problem with the smallest change that is correct.
5. Say which tests were missing or too weak, and write at least one new test.

Speak your reasoning aloud, as you would in the real round. Do not open `solution.py`, `solution.md` or `ai_review_answers.md` until you finish.

**Commands:** Run these from the root of the bank.

```text
practicebank test h012 --target candidate
git checkout -- coding/h012_task_manager_levels/ai_candidate.py
```

The first command runs the candidate against the tests in `test_solution.py`. The second command restores the original candidate, and it works once the card is committed.
