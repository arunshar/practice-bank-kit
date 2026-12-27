# h009 AI review card

**Task:** A traveler wants to fill a layover exactly with bookable experiences, and may book the same one many times. The code returns the fewest bookings that add up to the layover, or 0 when no exact fill exists. It also covers three extensions: the bookings themselves, the fullest booking that does not pass the layover, and a fast version for very long layovers. Read [question.md](question.md) for the full statement, the examples and the assumptions.

**What you have:** An AI assistant produced [ai_candidate.py](ai_candidate.py) from that prompt. It has the same public functions as the reference solution. Treat it as a pull request from a teammate whose work you have not checked.

**Your job in 30 minutes:**

1. Read the code before you run anything, and say what each function promises.
2. Find the problems.
3. Prove each problem with a failing input, the output you get and the output you expect.
4. Fix each problem in `ai_candidate.py` with the smallest change that is correct.
5. Say which tests were missing, and write them.

A green test run does not prove that the code is right, so keep reading after the tests pass.

**Commands:** Run these from the root of the bank.

```text
practicebank test h009 --target candidate
git checkout -- coding/h009_layover_experiences/ai_candidate.py
```

The first command runs the candidate against the tests. The second one restores the original candidate once the card is committed.

**When you finish:** Compare your notes with [ai_review_answers.md](ai_review_answers.md). Do not open that file earlier.
