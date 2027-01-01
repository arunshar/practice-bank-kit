# l012 AI review card

**Task:** A city is a rectangular grid of stations, homes and lakes. A truck moves in four directions and cannot cross a lake. The code must compute the distance and the response time from the nearest station to each home, the first minute when every home is covered, and the price of serving each cell and the whole city. Prices are percentages of a base price, with a cap. It must also update an existing distance grid when a new station opens. Read `question.md` for the full statement, the assumptions and the practice limits.

**What you have:** An AI assistant produced `ai_candidate.py` from that prompt. It has the same public functions as the reference solution. Nobody has reviewed it yet.

**Your job, in 30 minutes:**

1. Read the code before you run anything, and write down what you suspect.
2. Find the problems. Check correctness, edge cases and running time against `question.md`.
3. Prove each problem with a small failing input, the output that you get and the output that you expect. For a running time problem, show how the time grows with the input size.
4. Fix each problem with the smallest change that works.
5. Say which tests were missing, and write them.

Talk through your reasoning as you would with an interviewer. Do not open `solution.py`, `solution.md` or `ai_review_answers.md` until you finish.

**Commands:** Run these from the root of the bank.

```bash
# Run the candidate against the tests.
practicebank test l012 --target candidate

# Restore the original candidate. This works once the card is committed.
git checkout -- coding/l012_fire_station_distance/ai_candidate.py
```

A green test run does not prove that the code is right, so keep reading after the tests pass.
