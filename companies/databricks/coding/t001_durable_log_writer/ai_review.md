# t001 AI review card

**Task:** Thousands of threads share one log file. `push` must block until its record is safe on disk, and the records of one thread must stay in order. Many callers should share one slow sync. The file must also be repairable after a crash in the middle of a write. The code includes the group limits, the linger option and the rotating writer from the follow-ups. Read `question.md` for the full statement and the assumptions.

**The code:** An AI assistant wrote `ai_candidate.py` from that statement. It has the same public names as `solution.py`. Nobody has reviewed it yet.

**Your job (30 minutes):**

1. Read the code before you run anything, and write down what you suspect.
2. Find the problems.
3. Prove each one with a failing input. State the output that you get and the output that you expect.
4. Fix each problem in `ai_candidate.py` with the smallest change that is correct.
5. Say which tests were missing, and write them.

Talk while you work, as you would in the interview. Explain why each problem matters to a user of the library. A green test run does not prove that the code is correct.

**Commands:** Run these from the root of the bank.

```
practicebank test t001 --target candidate
git checkout -- coding/t001_durable_log_writer/ai_candidate.py
```

The first command runs the candidate against the tests. The second one restores the original candidate once this card is committed, so that you can practice again.

Open `ai_review_answers.md` only after your time is up.
