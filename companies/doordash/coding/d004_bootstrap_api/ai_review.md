# d004 AI review card

**Task:** Write a bootstrap endpoint that reads one user from three services and merges the replies into one response. The consumer service goes first, because its reply holds the id that payments and address need. A failed service leaves its part of the response empty, and the request still succeeds. The code also covers retries, a time limit for the whole request, a circuit breaker, a version where a consumer failure is fatal, and a smaller summary response. The full statement, with the exact rules and assumptions, is in [question.md](question.md).

**What you have:** An AI assistant produced [ai_candidate.py](ai_candidate.py) from that statement. It has the same public names as the drill. Nobody has reviewed it yet.

**Your job in 30 minutes:**

1. Read the code against the rules in question.md, before you run anything.
2. Find the problems.
3. Prove each problem with a failing input, the output you get, and the output you expect.
4. Fix each problem with the smallest change that works.
5. Say which tests were missing, and write them if time allows.

**Commands:** Run these from the root of the bank.

```text
practicebank test d004 --target candidate
git checkout -- coding/d004_bootstrap_api/ai_candidate.py
```

The first command runs the candidate against the tests. The second command restores the original candidate once the card is committed, so you can practice again.

**Rules:** Do not open solution.py, solution.md or ai_review_answers.md before you finish. A passing test run is not proof that the review is complete, so say aloud what the tests do and do not check.
