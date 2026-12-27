# f001 AI review card

**Task:** A rooted tree loses some of its nodes, and the children of a deleted node move up to the nearest surviving ancestor. The code must return the height that is left, counted in nodes or in edges. It must also find the fewest deletions that bring the height down to a limit, return such a set, and return a smallest set whose nodes lie as deep as possible. A flag can forbid deleting the root. Trees may have 100,000 nodes and may be one long chain. Read [question.md](question.md) for the full statement, including the examples and the assumptions.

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
practicebank test f001 --target candidate
```

Restore the original candidate once the card is committed:

```bash
git checkout -- coding/f001_tree_height_after_deletions/ai_candidate.py
```

The restore command discards your fixes. Copy the file to another place first if you want to keep a copy.
