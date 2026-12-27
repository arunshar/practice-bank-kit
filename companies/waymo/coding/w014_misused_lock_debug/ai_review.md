# w014 AI review card

**Task:** Many threads share one array of vehicle counts, with one entry per depot. The code moves vehicles from one depot to another under a lock, and a move must either happen completely or change nothing. The code also runs any block of work under a lock, reads all counts as they were at one moment, and supports a version with one lock per depot. The full statement, with every assumption, is in [question.md](question.md).

**Situation:** An AI assistant produced [ai_candidate.py](ai_candidate.py) from that statement. It covers the Python version of the base problem and the three variants. Nobody has reviewed it yet, and you decide whether it can be merged.

**Your job in 30 minutes:**

1. Read the code before you run anything, and compare it with the rules in the statement.
2. Find the problems.
3. Prove each problem with a small failing input, and write down the expected output and the actual output. When a problem depends on timing, write the steps of each thread in order.
4. Fix each problem in `ai_candidate.py` with the smallest change that works.
5. Say which tests were missing, and write them.

Talk while you work, as you would in the interview. Do not open `solution.md`, `solution.py` or `ai_review_answers.md` until you finish.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests. The run can take up to about half a minute, because some tests wait for threads.

```
practicebank test w014 --target candidate
```

Restore the original candidate for another attempt, once the card is committed:

```
git checkout -- coding/w014_misused_lock_debug/ai_candidate.py
```

A green test run does not prove that the code is correct, so check the statement as well as the tests.
