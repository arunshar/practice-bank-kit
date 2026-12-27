# a003 AI review card

**Task:** The program is a small key-value cache with a fixed number of places. `get` and `put` run in amortized $O(1)$ time. When a new key does not fit, the cache drops the key that has gone unused for the longest time. The file also holds the variants and follow-ups: a quick library version, a version that drops idle entries, a version with a time to live for each key, a thread-safe version, and a median over the last N comments. Read `question.md` for the full statement. Its "Assumptions" section settles the points that the question leaves open, and it is the contract for this review.

**Situation:** An AI assistant produced `ai_candidate.py` from that statement. The code is not ready to merge, and you are the reviewer.

**Your job in 30 minutes:**

1. Read the code before you run anything, and compare it with the contract.
2. Find the problems.
3. Prove each problem with a small failing input, the output that the code gives, and the output that the contract expects.
4. Fix each problem in `ai_candidate.py` with the smallest change that works.
5. Say which tests were missing, and write at least one of them.

Speak your reasoning aloud as you would in the interview. Treat a passing test suite as evidence only for the cases that it covers.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```bash
practicebank test a003 --target candidate
```

Restore the original candidate, once the card is committed:

```bash
git checkout -- coding/a003_lru_cache/ai_candidate.py
```

Do not open `ai_review_answers.md`, `solution.py` or `solution.md` before you finish.
