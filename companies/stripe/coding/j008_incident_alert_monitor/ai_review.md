# j008 AI review card

An AI assistant produced `ai_candidate.py` from the prompt in `question.md`. Your job is to review it before it is merged.

**Task:** The code reads a time-ordered log of payment outcomes and keeps a sliding window of recent rows for each merchant. It raises an alert for a merchant and error code when that pair has enough failures, both in absolute number and relative to successes. It clears the alert when a later log from that merchant shows that the conditions no longer hold. The `part` argument selects the rules, and `oldest_age` sets the largest age in seconds that still counts. The same logic is available as a batch function, `detect_incidents`, and as a streaming class, `IncidentMonitor`. Read `question.md` for the full statement, the examples and the assumptions.

**Your job in 30 minutes:**

1. Read `ai_candidate.py` and explain to yourself what each part does.
2. Find the problems.
3. Prove each problem with a failing input and the expected output.
4. Fix each problem in `ai_candidate.py` with the smallest change that works.
5. Say which tests were missing, and write them.

Keep `solution.py`, `solution.md` and `ai_review_answers.md` closed until you finish. Passing tests do not prove that the code is right, so compare the code with the statement as well.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```bash
practicebank test j008 --target candidate
```

Restore the original candidate once the card is committed:

```bash
git checkout -- coding/j008_incident_alert_monitor/ai_candidate.py
```
