# g010 AI review card

**Task:** Each envelope is a pair `[w, h]`, and one envelope fits inside another only when both its width and its height are strictly smaller. Rotation is not allowed, and each envelope is used at most once. The base function returns the length of the longest nested chain. The module also covers the variants from `question.md`: returning the chain itself, rotation, non-strict nesting, three-dimensional boxes, plain LIS and the mountain LIS. Read `question.md` for the full statement, the constraints and the assumptions.

**What you are given:** An AI coding assistant wrote `ai_candidate.py` for this prompt. It exposes the same public functions that `test_solution.py` imports, with the same signatures. The code looks clean, and its docstrings read as confident.

**Your job in 30 minutes:**

1. Read `ai_candidate.py` the way you would read a teammate's pull request.
2. Find every problem you can, in the base function and in every variant.
3. Prove each problem with a small failing input, the output the code gives, and the output it should give.
4. Fix each problem with the smallest change that makes it correct.
5. Say which tests were missing, and write a test for any problem that the current suite does not catch.

Talk through your reasoning out loud, as you would in the interview. The interviewer cares more about how you find and prove a bug than about how fast you type the fix.

**Commands:** Run these from the root of the bank.

```bash
practicebank test g010 --target candidate
git checkout -- coding/g010_russian_doll_envelopes/ai_candidate.py
```

The first command runs the candidate against the existing tests. The second command restores the original candidate when you want to start over. A green test run does not prove that the code is correct, so keep reading after the tests pass.
