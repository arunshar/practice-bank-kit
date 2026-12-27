# i004 AI review card

**Task:** A product service reads its database on every request. The change adds a cache in front of the repository, so that repeated lookups of one product cost one repository call. The service must keep working when the cache is down, and it must pass repository errors to the caller. The change also covers both variants. Updates and deletes must not leave old data behind, and many simultaneous misses on one product must share one load. Read `question.md` for the full rules, the assumptions and the examples.

**What you have:** An AI assistant produced `ai_candidate.py` from that prompt. The code has the same public names as the reference solution. Nobody has reviewed it yet, so treat it as a pull request from a teammate you do not know.

**Your job in 30 minutes:**

1. Read `question.md`, then read `ai_candidate.py` from top to bottom before you run anything.
2. Find the problems.
3. Prove each problem with a failing input. Write down the output you got and the output you expected.
4. Fix each problem with the smallest change that works.
5. Say which tests were missing, and write them.

Talk while you work, as you would in the interview. For each problem, name the rule in `question.md` that the code breaks. A passing test suite does not end the review, because the tests may have gaps too.

**Commands:** Run these from the root of the bank.

```bash
# run the candidate against the tests
practicebank test i004 --target candidate

# restore the original candidate once the card is committed
git checkout -- coding/i004_product_lookup_cache/ai_candidate.py
```

Keep `ai_review_answers.md` closed until you have finished.
