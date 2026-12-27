# w004 AI review card

**Setting:** An AI assistant was given the problem in `question.md` and produced `ai_candidate.py`. The code reads well, and the assistant said that it was finished. You are the engineer who must decide whether it can be merged.

**The task that the assistant received:** The input is a grid of empty cells, buildings and obstacles. A house goes on one empty cell, and people walk up, down, left or right through empty cells to reach each building. The module has three public functions:

- `shortest_total_distance(grid)` returns the smallest sum of distances from one house to all of the buildings, or `-1` when no house can reach them all.
- `best_house_cells(grid)` returns every house cell that has this smallest sum, ordered by row and then by column.
- `shortest_total_distance_open(grid)` returns the smallest sum when routes may cross any cell.

Read `question.md` for the full statement, the examples and the assumptions. Those rules decide what counts as correct.

**Your job in 30 minutes:**

1. Read `ai_candidate.py` before you run anything, and say aloud what each function promises.
2. Find the problems. Check correctness, edge cases and running time.
3. Prove each problem with a small failing input. State the expected output and the output that the code gives.
4. Fix each problem with the smallest change that you can defend.
5. Say which tests were missing, and write at least one of them.

A passing test run does not prove that the code is correct, so do not stop when the tests pass.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```
practicebank test w004 --target candidate
```

Restore the original candidate after your attempt. This works once the card is committed:

```
git checkout -- coding/w004_distance_to_all_buildings/ai_candidate.py
```

**When you finish:** Compare your notes with `ai_review_answers.md`. Do not open that file earlier, because it holds the full answer key.
