# i002 AI review card

**Task:** Friends share bills, and each bill has a payer, an amount in cents and a list of people who split it. The code must compute each person's net balance and return paybacks that bring every balance to zero. It must also offer a stateful `ExpenseGroup` class and a `settle_minimum` function that returns the shortest possible list of paybacks. Read `question.md` for the full statement, including the Variants, Follow-ups and Assumptions sections. Those rules are the specification for this review.

**What you have:** An AI assistant produced `ai_candidate.py` from that prompt. It has the same public names as the reference solution. Nobody has reviewed it yet.

**Your job (30 minutes):**

1. Read the code before you run anything, and say aloud what each function promises.
2. Find the problems. Check correctness, edge cases, state and running time against the rules in `question.md`.
3. Prove each problem with a small failing input, the output that the code gives and the output that you expect.
4. Fix each problem in `ai_candidate.py` with the smallest change that is fully correct.
5. Say which tests were missing, and write at least one of them.

A passing test run does not prove that the code is right, so keep reading after the tests pass.

**Commands:** Run these from the root of the bank.

- `practicebank test i002 --target candidate` runs the candidate against the tests.
- `git checkout -- coding/i002_group_expense_settlement/ai_candidate.py` restores the candidate once the card is committed.

Open `ai_review_answers.md` only after you finish.
