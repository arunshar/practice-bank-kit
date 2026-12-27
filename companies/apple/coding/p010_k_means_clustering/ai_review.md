# p010 AI review card

**Task:** Write K-means clustering with array operations. The code receives an `(N, D)` data array and an integer `k`, and it returns the final centroids and one label per point. The same module also holds the follow-ups: k-means++ seeding, random restarts, a mini-batch version, soft assignment and the silhouette score. The full statement is in `question.md`. Read its Assumptions section with care, because it holds the detailed rules.

**Situation:** An AI assistant produced `ai_candidate.py` from that statement. The code looks finished, and nobody has reviewed it yet. You decide whether it can ship.

**Your job (30 minutes):**

1. Read `ai_candidate.py` and compare it with the rules in `question.md`.
2. Find the problems.
3. Prove each problem with a failing input, the output that the code gives and the output that is expected.
4. Fix each problem in `ai_candidate.py` with the smallest change that works.
5. Say which tests were missing or too weak, and write at least one new test.

Read the code before you run the tests. Speak your reasoning aloud, as you would in the interview. A green test run does not prove that the code is correct.

**Commands:** Run these from the root of the bank.

```
practicebank test p010 --target candidate
git checkout -- coding/p010_k_means_clustering/ai_candidate.py
```

The first command runs the candidate against the tests. The second command restores the original candidate once the card is committed.

The answer key is in `ai_review_answers.md`. Open it only after you finish.
