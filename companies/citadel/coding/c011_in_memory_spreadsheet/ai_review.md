# c011 AI review card

**The task:** Build an in-memory spreadsheet. A cell holds a number or a formula over other cells, and a read always returns the current value. Formulas can be nested to any depth, a repeated reference is legal, and a circular formula raises `CycleError`. The base class is `Spreadsheet`. `ReadHeavySpreadsheet` does its formula work in the write, and `WriteHeavySpreadsheet` does it in the read. The full statement, including the evaluation limits and the error rules, is in `question.md`.

**The code:** An AI assistant produced `ai_candidate.py` from that statement. It looks finished, but nobody has reviewed it.

**Your job in 30 minutes:**

1. Read the code against the statement, and find the problems.
2. Prove each problem with a small failing input. Write down the expected output and the output that you get.
3. Fix each problem in `ai_candidate.py` with the smallest change that is correct.
4. Say which tests were missing, and write them.

Talk while you work, as you would in the interview. For each problem, explain what a user of the sheet would see.

**Commands:** Run these from the root of the bank.

```text
practicebank test c011 --target candidate
git checkout -- coding/c011_in_memory_spreadsheet/ai_candidate.py
```

The first command runs the candidate against the tests. The second command restores the original candidate, and it works once the card is committed.

Do not open `ai_review_answers.md` or `solution.py` before you finish. A green test run is not proof that the code is correct.
