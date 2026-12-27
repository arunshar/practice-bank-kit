# q004 AI review card

**Setup:** An AI assistant was given the match-3 board problem and produced `ai_candidate.py`. The code is clean and reads well, but nobody has reviewed it. You are the reviewer.

**Task:** The module holds the rules of a tile-matching game. A match is a full stretch of three or more equal non-zero tiles in one row or one column. The code must do these jobs:

- It lists the matches as `(value, length)` pairs or as `(row, col, direction, length)` tuples.
- It plays one round, which clears every matched tile and lets the rest fall.
- It plays rounds until the board is stable, either on a new board or on the given board.
- It wraps the same rules for JSON input and for plain text input.

Read [question.md](question.md) for the full statement. Its variants, constraints and assumptions are part of the contract.

**Your job in 30 minutes:**

1. Read `ai_candidate.py` from top to bottom and say aloud what each function promises.
2. Find the problems by comparing the code with the contract.
3. Prove each problem with a failing input, the output that the code gives and the output that you expect.
4. Fix each problem with the smallest change that you can defend.
5. Say which tests were missing, and write at least one of them.

Keep `solution.py`, `solution.md` and `ai_review_answers.md` closed until you finish.

**Commands:** Run these from the root of the bank.

```text
practicebank test q004 --target candidate
git checkout -- coding/q004_match_three_board/ai_candidate.py
```

The first command runs the candidate against the tests. The second command restores the original candidate once the card is committed.

**Talk while you work:** The interviewer wants to hear why you suspect a line before you run anything. A passing test run is evidence, but it is not a proof that the code is right.
