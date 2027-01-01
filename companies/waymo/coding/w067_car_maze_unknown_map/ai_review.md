# w067 AI review card

**Task:** A car looks for a goal in a maze that nobody shows you. You learn the neighbors of a position only when you visit it. The code must return a path to a goal, or `None` when no goal can be reached. It must also find a shortest path, respect a limit on the number of visits, and steer a car that really has to drive back out of dead ends. The full statement, the variants and the assumptions are in [question.md](question.md).

**What you have:** An AI assistant produced `ai_candidate.py` from that statement. It has the same public functions as the reference solution. Treat it as a pull request that you must review before it ships.

**Your job in 30 minutes:**

1. Read `question.md`, and then read the code before you run anything.
2. Find the problems. Check the results, the stated assumptions, the limit and the position of the car.
3. Prove each problem with a failing input, the output that you expect and the output that you get.
4. Fix each problem with the smallest change that works.
5. Say why a few simple grid examples would not show every problem.

**Commands:** Run these from the root of the bank.

```
practicebank test w067 --target candidate
git checkout -- coding/w067_car_maze_unknown_map/ai_candidate.py
```

The first command runs the candidate against the tests in `test_solution.py`. The second command restores the original candidate once the card is committed, so you can practice again.

**Advice:** Talk aloud while you read, as you would in the interview. A passing test suite is evidence, but it is not proof that the code meets the statement. Open `ai_review_answers.md` only after you finish.
