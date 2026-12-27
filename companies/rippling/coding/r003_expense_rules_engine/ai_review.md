# r003 AI review card

**Task:** Build a rules engine that checks corporate card expenses against company policy. Some rules judge one expense, and other rules judge the total of a trip. The engine also supports nested AND, OR and NOT conditions, rules that arrive as JSON, forbidden pairs of expense types, priorities, an indexed `RuleSet` for many rules, and a stream that updates trip totals one expense at a time. The full statement and its numbered assumptions are in [question.md](question.md).

**The code:** An AI assistant produced [ai_candidate.py](ai_candidate.py). It has the same public names, signatures and return types as the reference solution. Treat it as a pull request that you must approve or send back.

**Your job in 30 minutes:**

1. Read the code against the statement and the assumptions.
2. Find the problems.
3. Prove each problem with a failing input and the expected output.
4. Fix each problem with the smallest change that you can defend.
5. Say which tests were missing.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```bash
practicebank test r003 --target candidate
```

Restore the original candidate once the card is committed:

```bash
git checkout -- coding/r003_expense_rules_engine/ai_candidate.py
```

**Ground rules:** Read the code before you run the tests, and say your reasoning aloud. The test suite may not cover every rule in the statement, so a green run is not proof that the code is correct. Open `ai_review_answers.md` only after you finish.
