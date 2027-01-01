# p006 AI review card

**Task:** A directed graph has vertices `0` to `n - 1`, and an edge `[u, v]` means that `u` comes before `v`. The base function returns the lexicographically smallest ordering that obeys every edge, or an empty list when the graph has a directed cycle. The function `can_finish` solves the second problem, which asks only whether all courses can be finished. In its pairs `[a, b]`, course `b` comes first. The module also has a JSON wrapper and one function for each of the six variants. Read `question.md` for the full statement, the limits and the assumptions.

**What you have:** An AI assistant wrote `ai_candidate.py` as a complete answer to that prompt. It has the same public functions as the reference solution. Nobody has reviewed it yet.

**Your job:** You have 30 minutes.

1. Read `ai_candidate.py` and compare it with `question.md`.
2. Find the problems.
3. Prove each problem with a failing input, the output you get and the output you expect.
4. Fix each problem in `ai_candidate.py` with the smallest change that works.
5. Before you run the tests, write your own test for each problem.

Read the code before you run anything, because the interviewer wants to hear how you review it. A passing test suite does not prove that the code meets every requirement in `question.md`.

**Commands:** Run these from the root of the bank.

This command runs the candidate against the tests.

```
practicebank test p006 --target candidate
```

This command restores the original candidate once the card is committed.

```
git checkout -- coding/p006_dependency_order/ai_candidate.py
```

**When you finish:** Compare your notes with `ai_review_answers.md`. Do not open that file earlier.
