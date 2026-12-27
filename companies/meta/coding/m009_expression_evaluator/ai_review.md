# m009 AI review card

**Task:** Evaluate an arithmetic expression that arrives as a string. The base function handles non-negative integers, spaces and the operators `+`, `-`, `*` and `/`, and its division truncates toward zero. The other functions cover a line that prints a real-division result or `Invalid`, parentheses with unary minus, powers, and a table of custom operators. Read `question.md` for the full statement, and pay attention to its numbered assumptions, because they are the contract.

**Situation:** An AI assistant produced `ai_candidate.py` from that statement. It has the same public functions as the reference solution. Nobody has reviewed it yet.

**Your job in 30 minutes:**

1. Read the code and explain in a few sentences how it works.
2. Find the problems. Compare the code with the statement as you read, because the tests may not cover everything.
3. Prove each problem with a failing input, the output that the code gives and the output that the statement requires.
4. Fix each problem with a small change in `ai_candidate.py`.
5. Say which tests were missing, and write at least one of them.

**Commands:** Run these from the root of the bank.

- `practicebank test m009 --target candidate` runs the candidate against the tests.
- `git checkout -- coding/m009_expression_evaluator/ai_candidate.py` restores the original candidate once the card is committed.

**Rules:** Read the code before you run the tests. Do not open `solution.py`, `solution.md` or `ai_review_answers.md` until you finish. Talk aloud as you would in the interview.
