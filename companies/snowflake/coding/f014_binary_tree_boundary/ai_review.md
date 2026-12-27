# f014 AI review card

**Task:** Walk around the outside of a binary tree counter-clockwise and return the values as a list. The list holds the root, then the left edge from top to bottom, then all leaves from left to right, then the right edge from bottom to top. No node may appear twice. A second function returns the sum of the same values, and a third returns that sum for a tree with full levels that arrives as an array. A flag on both sum functions decides whether the root counts. Trees may have 10,000 nodes and may be one long chain. Read [question.md](question.md) for the full statement, including the examples, the variants and the assumptions.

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
practicebank test f014 --target candidate
```

Restore the original candidate once the card is committed:

```bash
git checkout -- coding/f014_binary_tree_boundary/ai_candidate.py
```

The restore command discards your fixes. Copy the file to another place first if you want to keep a copy.
