# u009 AI review card

**Task:** Write a parser that works out the value of nested calls such as `add(1, sub(3, 1))`. The same module also has a version that returns `None` for bad input, and two functions for ordinary infix text: one with `+` and `-`, and one with all four operators. All of them handle brackets and reject malformed text. The full statement, with the assumptions about spaces, signs, division and errors, is in [question.md](question.md).

**What you have:** An AI assistant produced `ai_candidate.py` from that statement. The code looks finished, but nobody has reviewed it.

**Your job in 30 minutes:**

1. Read the statement first, then read `ai_candidate.py`.
2. Find the problems.
3. Prove each problem with a failing input, the output that the code gives, and the expected output.
4. Fix each problem in `ai_candidate.py` with the smallest change that works.
5. Say which tests were missing from `test_solution.py`, and write them.

Try to find problems by reading before you run the tests. A real review often has no complete test suite, and a green run does not prove that the code follows the statement.

**Commands:** Run these from the root of the bank.

```text
practicebank test u009 --target candidate
git checkout -- coding/u009_nested_expression_evaluator/ai_candidate.py
```

The first command runs the candidate against the tests. The second command restores the original candidate once the card is committed.

Open `ai_review_answers.md` only after you finish.
