# b030 AI review card

**Task:** The prompt asked for a function that looks at an $n \times n$ tic-tac-toe board and says whether the game is over. The game is over when one player owns a whole row, column or main diagonal, or when the board is full. The prompt also asked for the variants and follow-ups: a check that knows the last move, a class that takes one move at a time in constant time and can undo, an early draw check, and a check for $k$ marks in a row. Read `question.md` for the full statement, and treat its Assumptions section as the specification.

**What you have:** An AI assistant produced `ai_candidate.py` in one pass. It has the same public names as the reference solution. Nobody has reviewed it yet, and you are the reviewer.

**Your job in 30 minutes:**

1. Read the code against the statement before you run anything. Write down what looks wrong.
2. Find the problems. Consider wrong answers, and also consider the limits and the running times that the statement and the docstrings promise.
3. Prove each problem with a small failing input. Give the output that you get and the output that you expect.
4. Fix each problem in `ai_candidate.py` with the smallest change that is correct.
5. Say which tests were missing or too weak, and write at least one new test.

**Commands:** Run these from the root of the bank.

```bash
practicebank test b030 --target candidate
git checkout -- coding/b030_tic_tac_toe/ai_candidate.py
```

The first command runs the candidate against the tests. The second command restores the original candidate, and it works once the card is committed.

**Rules:** Do not open `ai_review_answers.md`, `solution.py` or `solution.md` until your time is up. A passing test run is evidence, but it does not prove that the code meets every promise in the statement.

**Say it aloud:** For each problem, state the rule that the code breaks, the input that shows it, and the fix. Interviewers score the explanation as well as the patch.
