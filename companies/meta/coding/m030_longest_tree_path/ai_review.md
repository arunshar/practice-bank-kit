# m030 AI review card

**Task:** You get a tree and must find the longest walk between two of its nodes that never visits a node twice. The module has six functions. One takes the root of a binary tree and returns the length in links. One does the same for a tree with child lists. One takes a binary search tree and returns the longest path whose values are sorted. One takes a list of undirected edges and returns the length. One takes the same list and returns the labels along such a path. The last one takes weighted edges and returns the largest sum of weights. The full statement, with the constraints and assumptions, is in [question.md](question.md).

**Situation:** An AI assistant wrote [ai_candidate.py](ai_candidate.py). Nobody has reviewed it yet. You decide whether it can ship.

**Your job, in 30 minutes:**

1. Read the code and compare each function with its docstring and with question.md.
2. Find the problems.
3. Prove each problem with a failing input, the output that the code gives, and the output that is expected.
4. Fix each problem in `ai_candidate.py` with the smallest change that you can defend.
5. For each problem, name the test that fails, and write one more test that would catch it from a different input.

Speak your reasoning out loud, as you would with an interviewer. A passing test suite does not prove that the code is correct, so keep reading after the tests turn green.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```bash
practicebank test m030 --target candidate
```

Restore the original candidate, once the card is committed:

```bash
git checkout -- coding/m030_longest_tree_path/ai_candidate.py
```

**When you finish:** Compare your notes with [ai_review_answers.md](ai_review_answers.md). Do not open that file earlier.
