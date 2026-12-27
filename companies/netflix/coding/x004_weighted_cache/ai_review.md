# x004 AI review card

**Task:** Build a family of caches that limit the total weight of their entries. `WeightedCache` removes the heaviest entry first, `WeightedLRUCache` removes the least recently used entry first, and `ScoredWeightedCache` removes the entry with the lowest score first. The module also has a thread-safe wrapper and a small command runner. Read [question.md](question.md) for the full statement. Its variants and its numbered assumptions are part of the contract.

**Setup:** An AI assistant received that prompt and produced [ai_candidate.py](ai_candidate.py). The code looks finished, but nobody has reviewed it yet. You are the reviewer.

## Your job in 30 minutes

1. Read `ai_candidate.py` from top to bottom and compare it with the rules in `question.md`.
2. Find the problems.
3. Prove each problem with a small failing input. State the expected output and the output that the code gives.
4. Fix each problem in `ai_candidate.py` with the smallest change that works.
5. Say which tests were missing, and write them.

Talk while you work, as you would in the interview. Read the code before you run the tests, because the interviewer wants to hear how you reason about code that you did not write. A green test run does not prove that the code is correct.

## Commands

Run the candidate against the tests from the bank's root folder:

```
practicebank test x004 --target candidate
```

Restore the original candidate once the card is committed:

```
git checkout -- coding/x004_weighted_cache/ai_candidate.py
```

Open `ai_review_answers.md` only after you finish.
