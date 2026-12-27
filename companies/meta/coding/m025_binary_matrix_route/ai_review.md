# m025 AI review card

**Task:** The code works on a matrix of open and blocked cells. It finds the length of a shortest route between two opposite corners, returns the cells of such a route, and formats a route as text. It also covers four or eight directions, counting cells or moves, a depth-first search for any route, and a version with tight memory. Read `question.md` for the full statement, the examples and the assumptions.

**What you have:** An AI assistant produced `ai_candidate.py` from that statement. It has the same functions as the reference solution. Nobody has reviewed it yet.

**Your job (30 minutes):**

1. Read `ai_candidate.py` and explain each part aloud, as you would to an interviewer.
2. Find the problems.
3. Prove each problem with a small failing input. State the output that you get and the output that you expect.
4. Fix each problem with the smallest change that is correct.
5. Say which tests were missing, and write them.

Treat a green test as evidence and not as proof. Check the code against the statement as well as against the tests.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```bash
practicebank test m025 --target candidate
```

Restore the original candidate after you edit it. This works once the card is committed:

```bash
git checkout -- coding/m025_binary_matrix_route/ai_candidate.py
```

Do not open `ai_review_answers.md`, `solution.py` or `solution.md` before the 30 minutes are over.
