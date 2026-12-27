# f011 AI review card

**Task:** A server enforces several limits of the form "at most `limit` requests in any rolling window of `window` seconds". The arrival times come in order, and the code must return the times of the requests that it drops. Only accepted requests use quota in the main version. The code also covers the variants and follow-ups: a version that counts every arrival, an online limiter that many threads share, arrivals that come out of order, and a token bucket. Read [question.md](question.md) for the full statement, including the examples and the assumptions.

**What you get:** An AI assistant produced `ai_candidate.py` as its answer to this task. Nobody has reviewed it yet.

**Your job, in 30 minutes:**

1. Read the code and compare it with the rules in `question.md`.
2. Find the problems.
3. Prove each problem with a failing input, and write down the expected output.
4. Fix each problem with a small change.
5. Say which tests were missing.

Talk while you work, as you would in the interview. Do not open `ai_review_answers.md` or `solution.py` before you finish.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```bash
practicebank test f011 --target candidate
```

Restore the original candidate once the card is committed:

```bash
git checkout -- coding/f011_dropped_request_times/ai_candidate.py
```

The restore command discards your fixes. Copy the file to another place first if you want to keep a copy.
