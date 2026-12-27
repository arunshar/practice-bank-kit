# q005 AI review card

**Task:** A robot stands on a board, and each laser makes its whole row and its whole column unsafe. The robot picks one of four directions and walks straight until the next cell is unsafe or off the board. The code must return the largest number of steps over the four directions. The file also covers the variants: an unprotected start, a text grid with walls, text input, and many starts on one board. Read `question.md` for the full statement, the start rule, the input checks and the assumptions.

**Setup:** An AI assistant produced `ai_candidate.py` from that statement. It has the same public functions as the reference solution. Treat it as a pull request that you must approve or reject.

**Your job in 30 minutes:**

1. Read `ai_candidate.py` against `question.md` before you run anything.
2. Find the problems. Check the results, and also check that the code does what its docstrings claim.
3. Prove each problem with a failing input and the expected output. If a problem is not a wrong output, prove it with a measurement.
4. Fix each problem with the smallest change that is correct.
5. Say which tests were missing, and write them.

**Commands:** Run these from the root of the bank.

```bash
# run the candidate against the tests
practicebank test q005 --target candidate

# restore the candidate once the card is committed
git checkout -- coding/q005_robot_laser_board/ai_candidate.py
```

**Rules:** Do not open `solution.py`, `solution.md` or `ai_review_answers.md` before you finish. Passing tests do not prove that the code is right, so keep reading after the run turns green. Talk through your reasoning aloud, as you would with an interviewer.
