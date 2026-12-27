# n006 AI review card

**Task:** Build a cache for function results that evicts the least recently used entry. `LRU` lives in memory and needs a sound `generate_key`. `DurableLRU` must also come back after a crash with the same entries in the same order of use. The module also has the variants `simple_key`, `AccessLogLRU` and `BoundedLogLRU`. Read `question.md` for the full statement, and pay attention to its numbered assumptions, because they are part of the contract.

**Situation:** An AI assistant produced `ai_candidate.py` from that statement. A teammate wants to merge it and asks you for a review. The code is tidy, but nobody has checked that it is correct.

**Your job in 30 minutes:**

1. Read `ai_candidate.py` against the statement before you run anything. Write down each place that you doubt.
2. Find the problems. The existing tests may not reveal all of them.
3. Prove each problem with a small failing input. State the expected output and the actual output.
4. Fix each problem in `ai_candidate.py` with the smallest change that is correct.
5. Say which tests were missing or too weak, and write at least one new test.

Explain your reasoning aloud, as you would in the real round. Do not open `solution.py`, `solution.md` or `ai_review_answers.md` until you finish.

**Commands:** Run these from the root of the bank.

```bash
# run the candidate against the tests
practicebank test n006 --target candidate

# restore the original candidate once the card is committed
git checkout -- coding/n006_crash_safe_function_cache/ai_candidate.py
```
