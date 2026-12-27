# j003 AI review card

**Task:** A bank payment has arrived, and the code must decide which open invoice it settles. An invoice ID named in the memo is the strongest evidence, an exact amount comes next, and an amount within a tolerance comes last. The same module also holds an ID-only matcher, a matcher that knows about currencies, a function that spreads one payment over several invoices, and a flow that runs the matching through HTTP calls. Read [question.md](question.md) for the full statement, including the variants and the assumptions.

**Situation:** An AI assistant produced [ai_candidate.py](ai_candidate.py) from that statement. It has the same public functions as the reference solution. A teammate wants to merge it, and you are the reviewer.

**Your job in 30 minutes:**

1. Read the code against the statement before you run anything.
2. Find the problems.
3. Prove each problem with a failing input, and write down the expected output.
4. Fix each problem with the smallest change that works.
5. Say which tests were missing.

Talk aloud while you work, as you would in the interview. Keep `solution.py`, `solution.md` and `ai_review_answers.md` closed until you finish.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```bash
practicebank test j003 --target candidate
```

Restore the original candidate once the card is committed:

```bash
git checkout -- coding/j003_invoice_payment_matching/ai_candidate.py
```

**When you finish:** Compare your notes with `ai_review_answers.md`, which also has the scoring guide.
