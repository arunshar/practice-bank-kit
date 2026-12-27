# o003 AI review card

**Task:** The code is a ledger for GPU credits. Customers receive grants that stop being usable after some time, and they spend credit from the usable grant that expires soonest. The ledger must report the balance at any moment, and calls may arrive in any time order. The file also covers the base form with absolute expiry times, the two "permanent negative" readings, and two faster ledgers for long histories. Read `question.md` for the full statement, the variants, and the assumptions that settle the unclear cases.

**Situation:** An AI assistant produced `ai_candidate.py` from that statement. It has the same public classes and methods as the reference solution. Nobody has reviewed it yet.

**Your job in 30 minutes:**

1. Read `ai_candidate.py` and say aloud what each class promises.
2. Find the problems. Compare the code with `question.md`, and do not rely on the tests alone.
3. Prove each problem with a small failing input. Write down the output you get and the output you expect.
4. Fix each problem with the smallest change that is correct, and run the tests again.
5. Say which tests were missing, and write them.

**Suggested pace:** Spend about 10 minutes on reading, 15 minutes on proofs and fixes, and 5 minutes on missing tests and a spoken summary.

**Commands:** Run these from the root of the bank.

```bash
practicebank test o003 --target candidate
git checkout -- coding/o003_gpu_credits/ai_candidate.py
```

The first command runs the candidate against the tests. The second command restores the original candidate once the card is committed, so you can practice again.

**Rules:** Do not open `ai_review_answers.md`, `solution.md` or `solution.py` until you finish. Edit only `ai_candidate.py` and your own notes or tests.
