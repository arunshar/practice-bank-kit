# a005 AI review card

**Task:** Build an in-memory system that runs one parcel locker site. It places each package in the smallest free compartment that fits, creates a six-digit pickup code, and handles codes that expire. Three variants change the placement policy: shared compartments, VIP holdback and a waiting line. A fourth class, `LockerWorkflow`, splits delivery and pickup into reserve, begin and confirm steps that are safe to retry. Read [question.md](question.md) for the full statement, the constraints and the assumptions.

**The code:** An AI assistant produced [ai_candidate.py](ai_candidate.py) from that prompt. It has the same public classes and methods as the reference solution. Treat it as a pull request from a teammate whom you have not worked with before.

**Your job in 30 minutes:**

1. Read the code against the rules in question.md.
2. Find the problems.
3. Prove each problem with a failing input and the expected output.
4. Fix each problem with the smallest change that is correct.
5. Say which tests were missing, and write them if you have time.

Talk while you work. Say which rule you are checking, and say why the code follows it or breaks it.

**Commands:** Run them from the root of the bank.

Run the candidate against the tests:

```
practicebank test a005 --target candidate
```

Restore the original candidate once the card is committed:

```
git checkout -- coding/a005_amazon_locker/ai_candidate.py
```

**Answer key:** The answers are in `ai_review_answers.md`. Open that file only after you finish.
