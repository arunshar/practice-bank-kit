# f008 AI review card

**Task:** Build a rate limiter that runs in one process. Each client belongs to a tier, and each tier has a capacity and a refill rate. An operator can change a tier while the service runs, and the next request must follow the new values. A client without a usable tier is handled by one global default policy. Many threads may call the service at once. The code also covers the variant with a sliding window for each key. Read [question.md](question.md) for the full statement, including the examples, the constraints and the assumptions.

**What you get:** An AI assistant produced `ai_candidate.py` as its answer to this task. Nobody has reviewed it yet.

**Your job, in 30 minutes:**

1. Read the code and compare it with the rules in `question.md`.
2. Find the problems.
3. Prove each problem with a failing input, and write down the expected output.
4. Fix each problem with a small change.
5. Say which tests were missing.

Talk while you work, as you would in the interview. Do not open `ai_review_answers.md`, `solution.md` or `solution.py` before you finish.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```bash
practicebank test f008 --target candidate
```

Restore the original candidate once the card is committed:

```bash
git checkout -- coding/f008_tiered_request_limiter/ai_candidate.py
```

The restore command discards your fixes. Copy the file to another place first if you want to keep a copy.
