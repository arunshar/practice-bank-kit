# o004 AI review card

**Task:** Several people labeled a binary training set, and some of them are unreliable. The code scores each annotator against the others, removes the labels of the bad ones, retrains a small classifier, and compares it with the baseline on F1 and AUROC. It also covers the follow-ups: soft weighted targets, example selection within a drop budget, held-out label confidences, pairwise agreement and Cohen's kappa. The last section counts the multiplications of tensor operations for Variant 3. The full statement is in `question.md`, and its Assumptions section is part of the contract.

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
practicebank test o004 --target candidate

# restore the original candidate once the card is committed
git checkout -- coding/o004_noisy_annotators/ai_candidate.py
```

A green test run does not prove that the code is correct. Compare the code with every rule in the statement as well.
