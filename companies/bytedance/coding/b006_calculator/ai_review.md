# b006 AI review card

**Task:** Write a calculator for integer expressions held in a string. The expression uses `+`, `-`, `*` and `/`, spaces, and nested round brackets. A sign can stand in front of any operand. Division rounds toward zero. Read [question.md](question.md) for the full statement, the constraints and the assumptions.

**The code:** An AI assistant produced [ai_candidate.py](ai_candidate.py) from that statement. The file has three public functions, and `test_solution.py` imports all of them.

| Function | What it must do |
|---|---|
| `calculate(s)` | It evaluates the four operators with nested brackets and signs. |
| `calculate_no_parentheses(s)` | It evaluates the four operators with signs, and it rejects brackets. |
| `calculate_with_power(s)` | It adds `^` as a right-associative exponent. Its rules for signs, zero exponents and size limits are in the Assumptions section of the question. |

**Your job (30 minutes):**

1. Read the code before you run it. Write down what each helper promises and check that it keeps the promise.
2. Find the problems.
3. Prove each problem with a failing input and the expected output. Work out the expected output by hand from the question.
4. Fix each problem with the smallest change that is correct, and run the tests again.
5. Say which tests were missing or too weak, and write the ones you would add.

Speak your reasoning aloud, as you would in the interview. Do not assume that the code is right when the tests pass, and do not open `solution.py` or `ai_review_answers.md` until you finish.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```bash
practicebank test b006 --target candidate
```

Restore the original candidate after you edit it. This works once the card is committed:

```bash
git checkout -- coding/b006_calculator/ai_candidate.py
```
