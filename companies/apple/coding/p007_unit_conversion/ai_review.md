# p007 AI review card

**Task:** Every fact says that one unit of A equals some factor of units of B. The module offers three ways to use such facts. The first takes integer facts that form a tree under unit 0 and returns the amount of every unit in one unit 0, modulo a prime, with ratio queries as a variant. The second takes named units with real factors and answers a batch of conversion queries, also through a text reader. The third is a class that accepts facts and queries in any order and rejects a fact that contradicts the earlier ones. The full statement, the assumptions and the follow-ups are in [question.md](question.md).

**What you have:** An AI assistant produced [ai_candidate.py](ai_candidate.py). It has the same public functions and class as the reference solution. Treat it as a pull request that you must review before it ships.

**Your job in 30 minutes:**

1. Read the code against the statement and the assumptions, before you run anything.
2. Find the problems.
3. Prove each problem with a small failing input, the output that the code gives and the output that you expect.
4. Fix each problem with the smallest change that is correct.
5. Say which tests were missing, and write them.

Talk while you work, as you would in the interview. Explain why each change is right, and say what you checked and found to be correct.

**Commands:** Run these from the root of the bank.

```
practicebank test p007 --target candidate
git checkout -- coding/p007_unit_conversion/ai_candidate.py
```

The first command runs the candidate against the tests. The second command restores the original candidate once the card is committed, so you can practice again.

**After you finish:** Compare your notes with [ai_review_answers.md](ai_review_answers.md). Do not open that file earlier.
