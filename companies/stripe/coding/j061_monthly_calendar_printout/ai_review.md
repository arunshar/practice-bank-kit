# j061 AI review card

**Task:** Read a year and a month, and print the calendar of that month in a fixed text layout. You may not use any date or calendar library. The same module also returns the weekday of a date, applies the leap-year rule, and can start the week on any weekday. The full statement, the signatures and the limits are in `question.md`.

**Situation:** An AI assistant produced `ai_candidate.py` from that statement. Treat it as a change that you have been asked to review.

**Your job in 30 minutes:**

1. Read the code.
2. Find the problems.
3. Prove each one with a failing input and the expected output.
4. Fix it.
5. Say which tests were missing.

**Commands:** Run them from the root of the bank.

- `practicebank test j061 --target candidate` runs the candidate against the tests.
- `git checkout -- coding/j061_monthly_calendar_printout/ai_candidate.py` restores the candidate after your practice. This works once the card is committed.
