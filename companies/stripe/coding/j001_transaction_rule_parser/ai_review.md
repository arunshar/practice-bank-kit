# j001 AI review card

**Task:** Build a rule engine that accepts or blocks transactions. Each rule names an action and a condition, and the first rule whose condition holds decides the transaction. Conditions use flags, comparisons, `AND`, `OR` and nested parentheses. The same condition language also filters text records. Read `question.md` for the full statement, the variants and the assumptions.

**Situation:** An AI assistant produced `ai_candidate.py` from that statement. It covers the main task and the variants, and the assistant says that it is complete. You decide whether it can ship.

**Your job (30 minutes):**

1. Read `ai_candidate.py` and explain its structure aloud.
2. Find the problems. Compare the code with the statement line by line.
3. Prove each problem with a failing input, the output you get and the output you expect.
4. Fix each problem with the smallest change that works.
5. Say which tests were missing, and write them.

**Rules:** Read the code before you run the tests. A green test run does not prove that the code is right. Keep `solution.py`, `solution.md` and `ai_review_answers.md` closed until you finish.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```bash
practicebank test j001 --target candidate
```

Restore the original candidate once the card is committed:

```bash
git checkout -- coding/j001_transaction_rule_parser/ai_candidate.py
```
