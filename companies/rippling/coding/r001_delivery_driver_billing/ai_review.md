# r001 AI review card

**Task:** Build an in-memory billing service for a company that pays delivery drivers by the hour. The service adds up the cost of finished deliveries, pays drivers up to a cutoff time, and reports the largest number of different drivers who were active at the same instant in the last 24 hours. It also covers the variants with dated rates, delivery ids, exact rounding, peak windows and a limit on active deliveries. Read `question.md` for the full statement, and read its Assumptions section with care.

**What you have:** An AI assistant wrote `ai_candidate.py` in answer to that prompt. It implements the same public API as the reference solution. The code looks finished, and nobody has reviewed it yet.

**Your job in 30 minutes:**

1. Read the code against the contract in `question.md`.
2. Find the problems.
3. Prove each problem with a failing input, the output that the code gives, and the output that the contract requires.
4. Fix each problem in `ai_candidate.py` with the smallest change that is correct.
5. Say which tests were missing, and write at least one of them.

Speak your reasoning aloud, as you would in the interview. A passing test run does not prove that the code meets the whole contract. Do not open `solution.py`, `solution.md` or `ai_review_answers.md` before you finish.

**Commands:** Run these from the root of the bank.

This command runs the candidate against the tests:

```bash
practicebank test r001 --target candidate
```

This command restores the original candidate once the card is committed:

```bash
git checkout -- coding/r001_delivery_driver_billing/ai_candidate.py
```
