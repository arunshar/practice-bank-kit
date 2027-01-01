# g152 AI review card

**Task:** Write a parser that works out the value of nested calls such as `add(2, mul(3, pow(4, 5)))`. The module has one function for calls with exactly two arguments, one for argument lists of any length, and one that returns exact fractions. All of them must reject malformed text and values outside the signed 64-bit range. The full statement, with the assumptions about spaces, digits, division, powers and errors, is in [question.md](question.md).

**What you have:** An AI assistant produced `ai_candidate.py` from that statement. The code looks finished, but nobody has reviewed it.

**Your job in 30 minutes:**

1. Read the statement first, then read `ai_candidate.py`.
2. Find the problems.
3. Prove each problem with a failing input, the output that the code gives, and the expected output.
4. Fix each problem in `ai_candidate.py` with the smallest change that works.
5. Name the test in `test_solution.py` that catches each problem, and add one more input of your own for it.

Try to find problems by reading before you run the tests. A real review often has no complete test suite, and a green run does not prove that the code follows the statement.

**Commands:** Run these from the root of the bank.

```text
practicebank test g152 --target candidate
git checkout -- coding/g152_nested_function_expression/ai_candidate.py
```

The first command runs the candidate against the tests. The second command restores the original candidate once the card is committed.

Open `ai_review_answers.md` only after you finish.
