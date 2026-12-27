# a010 AI review card

**Task:** A seller has a fixed number of identical units and a list of requests, one per customer. Higher bids are served first. Customers with equal bids take turns in timestamp order, and each turn gives one unit. The module has three functions. The first returns the customers who end with nothing, the second returns the units that every customer receives, and the third returns the smallest stock that reaches every customer who asked for a unit. Read `question.md` for the full statement, the limits and the assumptions.

**The code:** An AI assistant wrote `ai_candidate.py` from that statement. It reads well, and nobody has reviewed it yet. Do not trust its comments or docstrings until you have checked them.

**Your job in 30 minutes:**

1. Read `ai_candidate.py` and compare it with every rule and limit in `question.md`.
2. Find the problems.
3. Prove each problem with a failing input. Write down what the code does and what you expect it to do.
4. Fix each problem with the smallest change that is correct.
5. Say which tests were missing or too weak, and write them.

Talk while you work, as you would with an interviewer. Try to read the code before you run the tests.

**Commands:** Run these from the root of the bank.

```
practicebank test a010 --target candidate
git checkout -- coding/a010_bid_priority_inventory/ai_candidate.py
```

The first command runs the candidate against the existing tests. The second command restores the original candidate once the card is committed.

Open `ai_review_answers.md` only after you finish.
