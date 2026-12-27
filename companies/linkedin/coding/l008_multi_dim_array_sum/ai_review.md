# l008 AI review card

**Task:** An array object stores integers in a rectangular grid, and the number of dimensions is known only when the program runs. The code may read the grid only through `get(indices)` and, for `arraySum`, `getDims()`. It must add up every element. It must also offer a second style of the same sum, a sum over a range of row-major positions, and a sum that uses several workers. The full statement, with its assumptions and follow-ups, is in [question.md](question.md).

**What you have:** An AI assistant produced [ai_candidate.py](ai_candidate.py) from that prompt. It implements all five public functions: `arraySum`, `sum_kd_array`, `sum_kd_array_alternative`, `sum_positions` and `sum_with_workers`. Nobody has reviewed it yet.

**Your job, in 30 minutes:**

1. Read the code against the statement before you run anything.
2. Find the problems.
3. Prove each problem with a failing input. Write down what the code does and what it should do.
4. Fix each problem with the smallest change that you can defend.
5. Say which tests were missing, and write them.

Talk while you work, as you would in the interview. The tests are a tool, and a passing test run does not prove that the code meets the statement.

**Commands:** Run these from the root of the bank.

```text
practicebank test l008 --target candidate
git checkout -- coding/l008_multi_dim_array_sum/ai_candidate.py
```

The first command runs the candidate against the tests. The second command restores the original candidate once the card is committed.

Open `ai_review_answers.md` only after you finish.
