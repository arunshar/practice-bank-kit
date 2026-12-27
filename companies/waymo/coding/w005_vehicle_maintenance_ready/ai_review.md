# w005 AI review card

**Task:** A vehicle has a log of maintenance entries, and each entry opens or ends a job of one type at one time. The code decides whether the vehicle is ready to drive. It also explains what is wrong with a log, answers readiness queries at given moments, and tracks a live feed. The full statement, with every assumption, is in [question.md](question.md).

**Situation:** An AI assistant produced [ai_candidate.py](ai_candidate.py) from that statement. It covers the base problem, the tie variant and follow-ups 1 to 3. Nobody has reviewed it yet, and you decide whether it can be merged.

**Your job in 30 minutes:**

1. Read the code before you run anything, and compare it with the rules in the statement.
2. Find the problems.
3. Prove each problem with a small failing input, and write down the expected output and the actual output.
4. Fix each problem in `ai_candidate.py` with the smallest change that works.
5. Say which tests were missing, and write them.

Talk while you work, as you would in the interview. Do not open `solution.py` or `ai_review_answers.md` until you finish.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```
practicebank test w005 --target candidate
```

Restore the original candidate for another attempt, once the card is committed:

```
git checkout -- coding/w005_vehicle_maintenance_ready/ai_candidate.py
```

A green test run does not prove that the code is correct, so check the statement as well as the tests.
