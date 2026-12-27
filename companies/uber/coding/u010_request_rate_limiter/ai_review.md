# u010 AI review card

**Task:** Decide, for each request, whether to accept or deny it. The base class gives each user a quota of accepted requests in a sliding time window. The other classes cover a token bucket that many threads share, one bucket per user, a leaky bucket queue, two window rules with less state, rules that change at run time, and batched token leases. The full statement, with the variants, follow-ups and assumptions, is in [question.md](question.md).

**The code:** An AI assistant produced `ai_candidate.py` from that statement. It has the same public names as the reference solution. Treat it as a pull request that you must approve or send back.

**Your job in 30 minutes:**

1. Read `question.md`, and then read the code against it.
2. Find the problems. Write down your suspicions before you run the tests.
3. Prove each problem with a small failing input. Give the output of the code and the expected output.
4. Fix each problem with the smallest change you can defend.
5. Say which tests were missing, and write them.

Talk while you work, as you would in the round. Keep `solution.py`, `solution.md` and `ai_review_answers.md` closed until you finish.

**Commands:** Run these from the root of the bank.

```bash
# run the candidate against the tests
practicebank test u010 --target candidate

# restore the original candidate, once the card is committed
git checkout -- coding/u010_request_rate_limiter/ai_candidate.py
```

A green test run is not proof that the code is correct. Check it against the statement as well.
