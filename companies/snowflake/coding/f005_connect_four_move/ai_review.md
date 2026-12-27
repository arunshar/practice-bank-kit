# f005 AI review card

**Task:** Decide whether one move wins on a Connect Four board. The caller gives the board, a cell and a player, and the function reports whether a new piece in that cell is part of at least four consecutive pieces of that player on a row, a column or a diagonal. A move onto an occupied cell is invalid and does not win. The code also covers the variants: two versions for a numeric board, a version for any line length, and a version in which the piece falls down a column. Read [question.md](question.md) for the full statement, including the examples and the assumptions.

**What you get:** An AI assistant produced `ai_candidate.py` as its answer to this task. Nobody has reviewed it yet.

**Your job, in 30 minutes:**

1. Read the code and compare it with the rules in `question.md`.
2. Find the problems.
3. Prove each problem with a failing input, and write down the expected output.
4. Fix each problem with a small change.
5. Say which tests were missing.

Talk while you work, as you would in the interview. Do not open `ai_review_answers.md` or `solution.py` before you finish.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```bash
practicebank test f005 --target candidate
```

Restore the original candidate once the card is committed:

```bash
git checkout -- coding/f005_connect_four_move/ai_candidate.py
```

The restore command discards your fixes. Copy the file to another place first if you want to keep a copy.
