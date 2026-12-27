# r006 AI review card

**Task:** An HR system must accept a change today that starts on a later date. `HRSystem` schedules changes to the manager, department, salary and title of an employee, answers what was in force on any date, and lists the history. It also covers the follow-ups on backdating, safe retries and the feed of due changes. `SalarySchedule` is the salary-only variant, with versions, cancellation, corrections and an audit trail. All data lives in SQLite. Read `question.md` for the full statement, the method contracts and the assumptions.

**The code:** An AI assistant produced `ai_candidate.py` from that prompt. It has the same public API as the reference solution. Treat it as a pull request from a colleague that you must approve or send back.

**Your job in 30 minutes:**

1. Read the code and compare it with the rules in `question.md`.
2. Find the problems.
3. Prove each problem with a failing input, and write down the expected output next to the actual output.
4. Fix each problem in `ai_candidate.py` with the smallest change that works.
5. Say which tests were missing from `test_solution.py`, and write them.

Read the code before you run the tests, because the round rewards your own reading. A green test run does not prove that the code is right. Keep `solution.py`, `solution.md` and `ai_review_answers.md` closed until you finish.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```bash
practicebank test r006 --target candidate
```

Restore the original candidate once the card is committed:

```bash
git checkout -- coding/r006_scheduled_employee_changes/ai_candidate.py
```
