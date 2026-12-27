# g013 AI review card

**Task:** You get an integer array, and you may overwrite at most one position with any integer. The base function returns the length of the longest contiguous block that is non-decreasing after that single edit. The module also has a bounds version that returns the block as a half-open pair, a constant-space scan, the no-edit and strict variants, and the at-most-`k`-edits follow-up with an optional strict mode. Read `question.md` for the full statement, the examples and the assumptions.

**What you are given:** An AI coding assistant wrote `ai_candidate.py` for this prompt. It exposes the same public functions that `test_solution.py` imports, with the same signatures. The code looks clean and it states its complexity with confidence.

**Your job in 30 minutes:**

1. Read `ai_candidate.py` the way you would read a teammate's pull request.
2. Find every problem you can, including wrong answers, broken variant rules and complexity that does not match the constraints.
3. Prove each problem with a small failing input, the output the code gives, and the output it should give.
4. Fix each problem with the smallest change that makes it correct.
5. Say which tests were missing, and write a test for any problem that the current suite misses.

Talk through your reasoning out loud, as you would in the interview. The interviewer cares more about how you find and prove a bug than about how fast you type the fix.

**Commands:** Run these from the root of the bank.

```bash
practicebank test g013 --target candidate
git checkout -- coding/g013_longest_nondecreasing_one_change/ai_candidate.py
```

The first command runs the candidate against the existing tests. The second command restores the original candidate when you want to start over. A green test run does not prove that the code is correct, so keep reading after the tests pass.
