# t003 AI review card

**Task:** Build counters that report how busy a system has been lately, and a key-value store that reports its own load. `HitCounter` answers `get_load` and `get_qps` for any window. `KeyValueStore` reports the QPS of its puts and the QPS of its gets over the last five minutes, and it uses a shorter span while it is still young. The file also holds two bare hit counters, an average latency variant and a counter that many threads can call. Read [question.md](question.md) for the full statement, the examples and the assumptions.

**What you get:** An AI assistant produced `ai_candidate.py` as its answer to this prompt. The code looks finished, but nobody has reviewed it.

**Your job in 30 minutes:**

1. Read the whole file before you run anything, and say aloud what each class promises.
2. Find the problems.
3. Prove each problem with a failing input. Write down the output that you get and the output that the question asks for.
4. Fix each problem with the smallest change that works.
5. Say which tests were missing, and write them.

A green test run does not prove that the code is right, so compare the code with the question too. Keep `solution.py`, `solution.md` and `ai_review_answers.md` closed until you finish.

**Commands:** Run them from the root of the bank.

Run the candidate against the tests:

```
practicebank test t003 --target candidate
```

Restore the original candidate once the card is committed:

```
git checkout -- coding/t003_kv_store_rolling_qps/ai_candidate.py
```
