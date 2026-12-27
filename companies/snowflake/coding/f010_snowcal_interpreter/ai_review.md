# f010 AI review card

**Task:** SnowCal is a tiny language with one integer variable, `X`, which starts at 0. A program is a list of text lines. A line can add to `X`, multiply `X`, open or close a function definition, or call a function. `run_program` returns the final value of `X`. The file also has `run_program_modulo` for a remainder answer, `run_program_int64` for a 64-bit variable that wraps, and `SnowCalSession` for lines that arrive one at a time. Read `question.md` for the full statement. Its "Assumptions" section settles the points that the question leaves open, and it is the contract for this review.

**Situation:** An AI assistant produced `ai_candidate.py` from that statement. The code is not ready to merge, and you are the reviewer.

**Your job in 30 minutes:**

1. Read the code before you run anything, and compare it with the contract.
2. Find the problems.
3. Prove each problem with a small failing input, the output that the code gives, and the output that the contract expects.
4. Fix each problem in `ai_candidate.py` with the smallest change that works.
5. Say which tests were missing, and write at least one of them.

Speak your reasoning aloud as you would in the interview. Treat a passing test suite as evidence only for the cases that it covers.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```bash
practicebank test f010 --target candidate
```

Restore the original candidate, once the card is committed:

```bash
git checkout -- coding/f010_snowcal_interpreter/ai_candidate.py
```

Do not open `ai_review_answers.md`, `solution.py` or `solution.md` before you finish.
