# b015 AI review card

**Task:** The program needs a stack that knows its minimum, a stack that knows its maximum, and a running median of a stream. It also needs the variants and the coded follow-ups. These are a max stack with `popMax`, a median that supports removal, a max stack that reports its median, a median for a small fixed range, an approximate quantile for a long stream, and a median that many threads can read. The full statement, the limits and the rules for ties, empty inputs and bad values are in [question.md](question.md).

**What you have:** An AI assistant produced `ai_candidate.py` from that statement. Nobody has reviewed it yet. It has the same classes and functions as the reference solution, and it runs against the same tests.

**Your job in 30 minutes:**

1. Read the code before you run anything, and write down what you suspect.
2. Find the problems. Compare the code with the rules in `question.md`, and also with the promises in its own docstrings.
3. Prove each problem with a small failing input. State the output that you got and the output that you expected. When a single output cannot show the problem, give a measurement and the value that you expected.
4. Fix each problem in `ai_candidate.py` with the smallest change that you can defend.
5. Say which tests were missing, and write at least one of them.

Talk while you work, as you would in the interview. Say why each fix is correct, and say what you checked and found to be fine.

**Commands:** Run these from the root of the bank.

```bash
# run the candidate against the tests
practicebank test b015 --target candidate

# restore the original candidate, once the card is committed
git checkout -- coding/b015_stacks_median/ai_candidate.py
```

**Rules:** Do not open `solution.py`, `solution.md` or `ai_review_answers.md` before you finish. Do not change `test_solution.py` to make a failure go away. You may add tests in a separate scratch file.

**Afterwards:** Compare your notes with `ai_review_answers.md`, and score yourself with the last section of that file.
