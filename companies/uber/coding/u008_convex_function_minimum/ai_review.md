# u008 AI review card

**Task:** You get a convex function that you can only call, and every call is expensive. The code must return a point close to its minimizer with as few calls as possible. The same module also covers a call budget, a search that uses the derivative, Newton's method, integer ranges, integer rectangles, a one-dimensional quadratic, and gradient descent inside a box. The full statement, the tie rules and the assumptions are in `question.md`.

**What you receive:** An AI assistant produced `ai_candidate.py` from that statement. It has the same public functions as the reference solution. Nobody has reviewed it yet.

**Your job (30 minutes):**

1. Read `question.md`, and then read `ai_candidate.py` from top to bottom.
2. Find the problems. Compare the code with the statement, and do not trust the docstrings.
3. Prove each problem with a failing input. Write down the actual output and the expected output.
4. Fix each problem with the smallest change that you can defend.
5. Say which tests were missing from `test_solution.py`, and write them.

Say your reasoning out loud as you work. Read the code before you run the tests, because a reviewer who only follows test failures learns less from this card. A passing test does not prove that a function is correct.

**Commands:** Run these from the root of the bank.

```bash
# Run the candidate against the existing tests.
practicebank test u008 --target candidate

# Restore the original candidate once the card is committed.
git checkout -- coding/u008_convex_function_minimum/ai_candidate.py
```

**When you finish:** Compare your notes with `ai_review_answers.md`. Do not open that file earlier.
