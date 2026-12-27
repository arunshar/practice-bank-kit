# j012 AI review card

**Task:** Payments arrive as one CSV string, and the code returns a CSV string with one fee per payment. Part 1 charges a percent rate plus a fixed number of cents that depend on the provider. Part 2 charges completed payments only and adds cheaper rates for Ireland. Part 3 takes the fee table as an argument and gives each merchant a discount that grows with the number of completed payments. Three flags change how payments are counted or how fees are rounded. A last variant looks up its rule by country, provider and status. The full statement, with every table and assumption, is in `question.md`.

**Situation:** An AI assistant produced `ai_candidate.py` from that statement. The code reads well, but nobody has checked it. You are the reviewer who decides whether it can ship.

**Your job in 30 minutes:**

1. Read the code against the statement before you run anything.
2. Find the problems.
3. Prove each problem with a failing input and the output that you expected.
4. Fix each problem with the smallest change that is correct.
5. Say which tests were missing.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```bash
practicebank test j012 --target candidate
```

Restore the original candidate after your attempt, once the card is committed:

```bash
git checkout -- coding/j012_transaction_fee_calculator/ai_candidate.py
```

**Rules:** Do not open `ai_review_answers.md`, `solution.py` or `solution.md` until you finish. Talk aloud as you would in the interview, and say what you check and why. A green test run does not prove that the code is correct.
