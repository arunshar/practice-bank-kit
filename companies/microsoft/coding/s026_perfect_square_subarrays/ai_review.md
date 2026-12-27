# s026 AI review card

**Task:** You get an array of positive integers from 1 to 200. `count_special_subarrays` returns how many contiguous, nonempty subarrays have a product with an odd number of divisors, which means that the product is a perfect square. Three variants go further. `longest_special_subarray` returns the length of the longest such subarray. `count_power_subarrays` counts the products that are a perfect `power`-th power. `count_special_subarrays_large` solves the base task for values up to 1000000. `question.md` has the full statement, the examples, the limits and the assumptions.

**The code:** An AI assistant produced `ai_candidate.py` from that statement. It has the same functions as the reference solution. Nobody has reviewed it yet.

**Your job (30 minutes):**

1. Read `ai_candidate.py` against `question.md`, and find the problems.
2. Prove each problem with a failing input, the output that the code gives and the output that you expect.
3. Fix each problem with the smallest change that works.
4. Say which tests were missing, and write them.

Say your reasoning out loud as you work. Explain why a suspicious line is correct when you decide to leave it alone.

**Suggested split:**

| Minutes | Step |
|---|---|
| 0 to 10 | Read the statement and the code, and note each suspicion before you run anything. |
| 10 to 20 | Run the tests, and write a small failing input for each problem. |
| 20 to 27 | Fix the code and run the tests again. |
| 27 to 30 | Name the missing tests and sum up. |

**Commands:** Run these from the root of the bank.

```bash
# Run the candidate against the tests.
practicebank test s026 --target candidate

# Restore the original candidate, once the card is committed.
git checkout -- coding/s026_perfect_square_subarrays/ai_candidate.py
```

The number of failing tests says nothing about the number of problems in the code.

Open `ai_review_answers.md` only after you finish.
