# w001 AI review card

**Task:** Write K-means clustering with NumPy as the only library. The module has the two steps on their own (`assign_labels` and `update_centroids`), the full run from a random start (`kmeans`), a run from a given start with a movement threshold (`kmeans_from`), the same run written with other array operations (`kmeans_second_way`), and k-means++ seeding (`kmeans_plus_plus_start` and `kmeans_plus_plus`). Read `question.md` for the full statement. Its Assumptions section is part of the contract.

**Situation:** An AI assistant produced `ai_candidate.py` from that prompt. You are the reviewer, and you decide whether the code can ship.

**Your job, in 30 minutes:**

1. Read `ai_candidate.py` and find the problems.
2. Prove each problem with a failing input, the output that the code gives and the output that the question requires.
3. Fix each problem in `ai_candidate.py` with the smallest change that is correct.
4. Say which tests were missing, and write them.

Speak your reasoning aloud, as you would with an interviewer. Read the code before you run the tests. A green test run does not prove that the code is correct.

**Commands:** Run these from the root of the bank.

```bash
# Run the candidate against the tests.
practicebank test w001 --target candidate

# Restore the original candidate, once the card is committed.
git checkout -- coding/w001_kmeans_numpy/ai_candidate.py
```

Open `ai_review_answers.md` only after you finish.
