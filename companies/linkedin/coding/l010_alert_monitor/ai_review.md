# l010 AI review card

**Task:** Build a monitor for a stream of alerts that arrive in time order. It reports how many alerts came in the last 15 minutes, how many alerts of each severity fall in the hour block of the latest alert, and which later minute in the last 15 first beats each minute's volume. The same file also holds two plain functions for the volume question and two variant classes. `AlertHistory` answers questions about any time, and `VolumeStream` gives volume answers as the minutes close. The full statement, with the boundary rules and assumptions, is in `question.md`.

**Situation:** An AI assistant produced `ai_candidate.py` from that statement. A teammate wants to merge it, and you are the reviewer.

**Your job (30 minutes):**

1. Read the code against `question.md`.
2. Find the problems.
3. Prove each problem with a failing input, and state the output that you expected.
4. Fix each problem in `ai_candidate.py` with the smallest change that works.
5. Say which tests were missing, and write them if you have time.

Read the code before you run the tests. A passing test run does not prove that the code is correct, so check the rules in `question.md` one by one. Do not open `ai_review_answers.md` until you finish.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```
practicebank test l010 --target candidate
```

Restore the original candidate once the card is committed:

```
git checkout -- coding/l010_alert_monitor/ai_candidate.py
```
