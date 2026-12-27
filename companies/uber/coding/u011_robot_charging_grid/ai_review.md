# u011 AI review card

**Task:** A robot crosses a grid from `S` to `D`. Each move uses one unit of battery, and entering a `C` cell fills the battery again. The code must find the route with the fewest charges, then the smallest battery capacity, then the fewest moves. It must also return the route itself, solve the version where moves come before capacity, and solve the version with a fixed battery. The full statement, the examples and the assumptions are in `question.md`.

**Situation:** An AI assistant wrote `ai_candidate.py` as its answer to this task. The code reads well, but nobody has reviewed it. You decide whether it can ship.

**Your job (30 minutes):**

1. Read `ai_candidate.py` and compare it with the rules in `question.md`.
2. Find the problems. Say each one out loud as you would in the interview.
3. Prove each problem with a failing input. Write down the output that you get and the output that you expect.
4. Fix the code in `ai_candidate.py`, and keep the public functions unchanged.
5. Say which tests were missing, and write them.

A passing test run is evidence, but it is not a proof. Read the code before you run the tests, and explain why each fix is correct.

**Commands:** Run these from the root of the bank.

```bash
practicebank test u011 --target candidate
```

This command runs `ai_candidate.py` against the tests in `test_solution.py`.

```bash
git checkout -- coding/u011_robot_charging_grid/ai_candidate.py
```

This command restores the original candidate once the card is committed. It discards your edits, so save them first if you want to keep them.

Open `ai_review_answers.md` only after you finish.
