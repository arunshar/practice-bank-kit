# l005 AI review card

**Task:** Build an integer stack that can also report and remove its largest value. When the largest value appears more than once, `pop_max()` removes the copy that was pushed last. The file also holds the Min Stack variant and the two coded follow-ups, which are the stack for rare `pop_max` calls and the stack that threads can share. Read `question.md` for the full statement, the cost targets and the assumptions.

**The code:** An AI assistant produced `ai_candidate.py` from that statement. It has the same public classes and methods as the reference solution. Treat it as a pull request from a colleague, and do not trust its docstrings until you have checked them.

**Your job in 30 minutes:**

1. Read the code before you run anything, and say aloud what each class promises.
2. Find the problems.
3. Prove each problem with a failing input, the output you got and the output you expected. If the problem is about cost, show a measurement.
4. Fix each problem with the smallest change that works.
5. Say which tests were missing, and write at least one of them.

**Commands:** Run these from the root of the bank.

```bash
# Run the candidate against the tests.
practicebank test l005 --target candidate

# Restore the original candidate once this card is committed.
git checkout -- coding/l005_max_stack/ai_candidate.py
```

Keep `ai_review_answers.md` closed until you finish.
