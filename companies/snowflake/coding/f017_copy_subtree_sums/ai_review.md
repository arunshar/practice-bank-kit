# f017 AI review card

**Task:** Two binary trees have the same shape. The code must replace each value in the second tree with the total of the matching subtree in the first tree, and it must return the second tree. A second function does the same job on one complete tree that arrives as a level-order list. A third function does the tree job with a limited number of threads. Trees may have 100,000 nodes and may be one long chain. Read [question.md](question.md) for the full statement, including the examples and the assumptions.

**What you get:** An AI assistant produced `ai_candidate.py` as its answer to this task. Nobody has reviewed it yet.

**Your job, in 30 minutes:**

1. Read the code and compare it with the rules in `question.md`.
2. Find the problems.
3. Prove each problem with a failing input, and write down the expected output.
4. Fix each problem with a small change.
5. Say which tests were missing.

Talk while you work, as you would in the interview. Do not open `ai_review_answers.md`, `solution.md` or `solution.py` before you finish.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```bash
practicebank test f017 --target candidate
```

Restore the original candidate once the card is committed:

```bash
git checkout -- coding/f017_copy_subtree_sums/ai_candidate.py
```

The restore command discards your fixes. Copy the file to another place first if you want to keep a copy.
