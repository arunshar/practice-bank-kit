# l007 AI review card

**Task:** You have a coin that returns 0 with a fixed probability p and 1 otherwise, and nobody tells you p. Use it to return an integer from 0 to 6, each with probability exactly 1/7. The same module also covers these parts:

- `get_random_below(n, coin)` returns a uniform integer in [0, n).
- `get_random_01_biased(p, fair_coin)` goes the other way. It uses a fair coin to return 0 with probability exactly p.
- `get_random_01_biased_few_calls(p, fair_coin)` does the same with a mean of at most 2 fair flips.
- `random_point_in_disk(radius, unit_random)` returns a point that is uniform over the area of a disk.

The full statement, with the limits and the assumptions, is in `question.md`.

**The code:** An AI assistant produced `ai_candidate.py` from that statement. Treat it as a pull request that you must approve or reject.

**Your job (30 minutes):**

1. Read the code before you run anything, and say aloud what each function promises.
2. Find the problems.
3. Prove each problem with a failing input. State the output that the code gives and the output that you expected. For a random function, an exact probability or a scripted coin is a valid proof.
4. Fix each problem with the smallest change that you can defend.
5. Say which tests were missing or too weak, and write the ones that you would add.

**Commands:** Run these from the root of the bank.

```bash
# Run the candidate against the tests.
practicebank test l007 --target candidate

# Restore the original candidate. This works once the card is committed.
git checkout -- coding/l007_uniform_from_biased_coin/ai_candidate.py
```

Do not open `ai_review_answers.md`, `solution.md` or `solution.py` until you finish.
