# d013 AI review card

**Task:** The code builds customer refunds as two services. The policy service decides whether a refund is allowed and keeps the balance of each payment. The execution service sends approved refunds to an outside payment provider. The two services exchange plain dictionaries. A refund can cover the whole order, a plain amount or some items. The file also covers reduce to fit, the fraud limits, provider callbacks, retries and the HTTP routes. Read `question.md` for the full statement, the provider contract and the numbered assumptions.

**Situation:** An AI assistant produced `ai_candidate.py` from that statement. Nobody has reviewed the code. You own the decision to merge it.

**Your job in 30 minutes:**

1. Read the code before you run anything, and write down what you suspect.
2. Find the problems.
3. Prove each problem with a failing input and the expected output.
4. Fix each problem with the smallest change that works.
5. Say which tests were missing, and write at least one of them.

Talk aloud as you work, as you would in the interview. A passing test run does not prove that the code is right.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```
practicebank test d013 --target candidate
```

Restore the candidate after you edit it, once the card is committed:

```
git checkout -- coding/d013_customer_refund_services/ai_candidate.py
```

**Answer key:** The answers are in `ai_review_answers.md`. Open that file only after you finish.
