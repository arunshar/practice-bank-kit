# c009 AI review card

**Task:** The code keeps a set of weighted items and returns a random item with chance equal to its weight over the total weight. `WeightedPicker` supports inserts, deletes, weight updates, single picks and draws of several different items. `FixedWeightPicker` covers the case in which the weights are given once and never change. In both classes, `owner_of_ticket` exposes the lookup without randomness. Read `question.md` for the full statement, the complexity targets and the assumptions. A marked block at the end of the file holds `remove`, `sample`, `TickerPortfolio` and `TickerStreamSampler`. That block was added later and is not part of this review.

**Where the code came from:** An AI assistant produced `ai_candidate.py` from that statement. Nobody has reviewed it yet. Treat it as a pull request that you must approve or repair.

**Your job in 30 minutes:**

1. Read `ai_candidate.py` from top to bottom and say aloud what each part promises.
2. Find the problems. Check the code against every rule in `question.md`, because a passing test does not prove that a rule holds.
3. Prove each problem with a small failing input. Write down the output that the code gives and the output that the statement requires.
4. Fix each problem with the smallest change that you can defend.
5. Say which tests were missing, and write at least one of them.

**Commands:** Run these from the root of the bank.

```
practicebank test c009 --target candidate
git checkout -- coding/c009_weighted_random_pick/ai_candidate.py
```

The first command runs the candidate against the tests. The second command restores the original candidate once the card is committed.

**Rules:** Do not open `solution.py`, `solution.md` or `ai_review_answers.md` before you finish. Try to read the code before you run the tests, because the interviewer wants to hear how you reason about it.
