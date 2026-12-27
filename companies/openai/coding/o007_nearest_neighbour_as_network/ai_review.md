# o007 AI review card

**Task:** The code classifies each query with the label of its closest training point. It does this first with plain NumPy and squared Euclidean distance, and then as an affine layer `Wx + b` followed by an activation. It also covers the variants: one query at a time, class scores, Manhattan distance, cosine similarity, and prediction in blocks. The full statement is in `question.md`, and its Assumptions section is part of the contract.

**Situation:** An AI assistant produced `ai_candidate.py` from that statement. The code reads well, but nobody has reviewed it. You decide whether it can be merged.

**Your job in 30 minutes:**

1. Read `question.md` and then `ai_candidate.py`. Write down your suspicions before you run anything.
2. Find the problems.
3. Prove each problem with a small failing input, the output that the code gives, and the output that you expect.
4. Fix each problem in `ai_candidate.py` with the smallest change that works.
5. Say which tests were missing, and write them.

Talk aloud as you work. Do not open `solution.py`, `solution.md` or `ai_review_answers.md` until you finish.

**Commands:** Run these from the root of the bank.

```bash
# run the candidate against the tests
practicebank test o007 --target candidate

# restore the original candidate once the card is committed
git checkout -- coding/o007_nearest_neighbour_as_network/ai_candidate.py
```

A green test run does not prove that the code is correct. Compare the code with every rule in the statement as well.
