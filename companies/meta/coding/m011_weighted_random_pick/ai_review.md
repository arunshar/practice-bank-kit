# m011 AI review card

**Task:** You are given a list of positive integer weights. The code must draw index `i` with probability `w[i] / sum(w)`, and it must also say which index owns a given numbered ticket. The module has four public names. `WeightedPicker` is the basic version, `FastWeightedPicker` is built for millions of draws, `CityPicker` draws cities by population, and `run_city_draws` answers a whole text input. Read [question.md](question.md) for the full statement, the constraints and the assumptions.

**Situation:** An AI assistant produced `ai_candidate.py` from that statement. The code reads well, and nobody has reviewed it yet. Treat it as a pull request that you must approve or repair.

**Your job (30 minutes):**

1. Read `ai_candidate.py` against the statement before you run anything.
2. Find the problems.
3. Prove each one with a small failing input, the output you get and the output you expect.
4. Fix each one with the smallest change that is correct.
5. Say which tests were missing, and write them.

Talk aloud while you work, as you would with an interviewer. Do not open `solution.py`, `solution.md` or `ai_review_answers.md` until you finish.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```
practicebank test m011 --target candidate
```

Restore the original candidate after you edit it. This works once the card is committed:

```
git checkout -- coding/m011_weighted_random_pick/ai_candidate.py
```

**When you finish:** Compare your notes with [ai_review_answers.md](ai_review_answers.md).
