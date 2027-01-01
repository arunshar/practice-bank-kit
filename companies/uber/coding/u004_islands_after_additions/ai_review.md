# u004 AI review card

**Task:** A map starts as all water, and cells turn into land one at a time. The code must report the number of islands after every addition, where only up, down, left and right connect cells. The map can be far too large to build, so memory must depend on the additions only. The same file also covers the variants: the largest island after each addition, text input, the class `IslandMap`, a finished grid, and the rotting oranges. Read `question.md` for the full statement, the constraints and the assumptions.

**Situation:** An AI assistant produced `ai_candidate.py` as its answer to this question. Your team wants to merge it, and you are the reviewer.

**Your job in 30 minutes:**

1. Read `ai_candidate.py` against `question.md`. Do not open `solution.py`, `solution.md` or `ai_review_answers.md` yet.
2. Find the problems. Check correctness, edge cases, and the time and memory that the constraints require.
3. Prove each problem with a small failing input. Write down the output that the code gives and the output that you expect. For a cost problem, give the input shape and the number of steps.
4. Fix each problem in `ai_candidate.py` with the smallest change that you can defend.
5. Say what kind of test catches each problem, and write at least one such test yourself.

**Commands:** Run these from the root of the bank.

```
practicebank test u004 --target candidate
```

This runs the candidate against the tests. Read the code first, and run the tests after you have your own list.

```
git checkout -- coding/u004_islands_after_additions/ai_candidate.py
```

This restores the original candidate once the card is committed.

**Say aloud:** Explain what you check and why, as you would in the interview. State how sure you are of each finding before you run anything.
