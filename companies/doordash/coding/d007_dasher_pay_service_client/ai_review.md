# d007 AI review card

An AI assistant produced `ai_candidate.py` in this folder. Your job is to review it as if a teammate had asked you to approve it for production.

**Task it was given:** Compute what a dasher earns from a day of orders. One rule pays every minute that has at least one open order, and it pays that minute once. A small client reads the orders from a service and applies this rule. A second rule pays each open order separately, and a `POST /payout` handler applies it to activity records that come from an upstream endpoint. Times are whole minutes, pay is an exact `Decimal`, and amounts are rounded to cents once at the edge. The full statement, with the constraints and assumptions, is in `question.md`.

**Your job in 30 minutes:**

1. Read `question.md`, and then read `ai_candidate.py` from top to bottom before you run anything.
2. Find the problems.
3. Prove each problem with a failing input, the output that the code gives, and the output that is expected.
4. Fix each problem with the smallest change that is correct.
5. Say which tests were missing, and write them.

Talk while you work. Say what each function promises, which input would break that promise, and why your fix is enough. A passing test suite does not prove that the code is correct, so do not stop reading when the tests pass.

**Commands:** Run these from the root of the bank.

```text
practicebank test d007 --target candidate
git checkout -- coding/d007_dasher_pay_service_client/ai_candidate.py
```

The first command runs the candidate against the tests in `test_solution.py`. The second command restores the original candidate once the card is committed, so that you can practice again.

Do not open `ai_review_answers.md`, `solution.py` or `solution.md` until you finish.
