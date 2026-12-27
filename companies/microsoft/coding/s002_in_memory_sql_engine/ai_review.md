# s002 AI review card

**Task:** Build a small database class, `InMemoryDB`, that loads one table from a CSV string. It must parse the CSV with its own code, select columns, filter rows, and sort by several columns. The file also covers the later parts: aggregates with an optional `GROUP BY`, and the insert, update and delete methods. `question.md` has the full statement, the examples and the assumptions. Read the assumptions closely, because they define the exact results for the edge cases.

**The code:** An AI assistant produced `ai_candidate.py` from that statement. It has the same public API as the reference solution. Nobody has reviewed it yet.

**Your job (30 minutes):**

1. Read `ai_candidate.py` against `question.md`, and find the problems.
2. Prove each problem with a failing input, the output that the code gives and the output that you expect.
3. Fix each problem with the smallest change that works.
4. Say which tests were missing, and write them.

Say your reasoning out loud as you work. Explain why a suspicious line is correct when you decide to leave it alone.

**Suggested split:**

| Minutes | Step |
|---|---|
| 0 to 12 | Read the statement and the code, and note each suspicion before you run anything. |
| 12 to 20 | Run the tests, and write a small failing input for each problem. |
| 20 to 27 | Fix the code and run the tests again. |
| 27 to 30 | Name the missing tests and sum up. |

**Commands:** Run these from the root of the bank.

```bash
# Run the candidate against the tests.
practicebank test s002 --target candidate

# Restore the original candidate, once the card is committed.
git checkout -- coding/s002_in_memory_sql_engine/ai_candidate.py
```

The number of failing tests says nothing about the number of problems in the code.

Open `ai_review_answers.md` only after you finish.
