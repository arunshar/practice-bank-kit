# f071 AI review card

**Task:** Build a cache with a fixed capacity that evicts the key with the fewest uses. When several keys are tied, the one whose last use is the oldest leaves. Both `get` and `put` must take constant time on average, and memory must stay proportional to the number of stored keys. The code also covers two follow-ups: a cache with `delete` and `resize`, and a cache that threads share. Read [question.md](question.md) for the full statement, including the examples and the assumptions.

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
practicebank test f071 --target candidate
```

Restore the original candidate once the card is committed:

```bash
git checkout -- coding/f071_lfu_cache/ai_candidate.py
```

The restore command discards your fixes. Copy the file to another place first if you want to keep a copy.
