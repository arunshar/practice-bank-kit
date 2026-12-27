# t004 AI review card

**Task:** The code plays tic-tac-toe on a board with `M` rows and `N` columns, where `K` connected marks win. It prints the board after every move and reports a win, a draw or a game that continues. It can also play as player 2 at three levels: random, basic and perfect. Two more parts are an early draw check and a version for very large boards. The full statement, with all assumptions, is in [question.md](question.md).

**Situation:** An AI assistant produced `ai_candidate.py` from that statement. The code has the same public names as the reference solution. You are the reviewer, and nobody has approved the code yet.

**Your job in 30 minutes:**

1. Read `question.md` and then `ai_candidate.py`. Say out loud what each part promises.
2. Find the problems.
3. Prove each problem with a failing input, the output that you got and the output that you expected.
4. Fix each problem in `ai_candidate.py` with the smallest change that you can defend.
5. Say which tests were missing from `test_solution.py`, and write them if time allows.

**Commands:** Run these from the root of the bank.

```bash
practicebank test t004 --target candidate
```

This command runs the candidate against the tests. A green run is not proof that the code is right, so compare the code with the statement as well.

```bash
git checkout -- coding/t004_tic_tac_toe/ai_candidate.py
```

This command restores the original candidate once the card is committed.

Open `ai_review_answers.md` only after you finish.
