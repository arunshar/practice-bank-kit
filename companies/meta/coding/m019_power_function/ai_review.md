# m019 AI review card

**Task:** Given a number `x` and a whole number `n` that may be negative, return `x` raised to the power `n` as a float in $O(\log |n|)$ time, without the language's own power function. The module also covers a recursive version that follows the same rules, and a modular version for integers that supports a negative exponent when the inverse exists. Read `question.md` for the full statement, the assumptions and the error rules.

**The code:** An AI assistant produced `ai_candidate.py`. It has the same public functions as the exercise. Its docstrings state what the assistant claims about results and complexity.

**Your job (30 minutes):**

1. Read `ai_candidate.py` and compare it with the contract in `question.md`.
2. Find the problems. Check correctness, edge cases and the stated complexity.
3. Prove each problem with a failing input, the output that the code gives and the output that you expected.
4. Fix each problem with the smallest change that you can defend.
5. Say which tests were missing or too weak, and write at least one of them.

Talk while you work, as you would with an interviewer. Read the code and form your own list before you run the tests. A passing test suite does not prove that the code is right.

**Commands:** Run these from the root of the bank.

- `practicebank test m019 --target candidate` runs the candidate against the tests.
- `git checkout -- coding/m019_power_function/ai_candidate.py` restores the original candidate once the card is committed.

Open `ai_review_answers.md` only after you finish.
