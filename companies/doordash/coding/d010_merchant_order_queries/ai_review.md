# d010 AI review card

**Task:** A food delivery database holds merchants, menu items, dashers, orders and order lines. The code answers four reporting questions with SQL inside Python functions. It labels delivered orders by size, ranks merchants by revenue, finds the share of active merchants that are fully vegetarian, and counts deliveries per dasher in a period. It also covers the eleven variants. Read `question.md` for the full statement, because its rules and assumptions decide what counts as correct.

**What you have:** An AI assistant produced `ai_candidate.py` from that prompt. It has the same public functions as the reference solution. Nobody has reviewed it yet.

**Your job in 30 minutes:**

1. Read the code before you run anything, and write down what looks suspicious.
2. Find the problems.
3. Prove each problem with a small failing input, and state the expected output next to the actual output.
4. Fix each problem in `ai_candidate.py` with the smallest change that is correct.
5. Say which tests were missing, and write at least one of them.

Talk aloud while you work. Do not open `ai_review_answers.md`, `solution.py` or `solution.md` until you finish.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```
practicebank test d010 --target candidate
```

Restore the original candidate once the card is committed:

```
git checkout -- coding/d010_merchant_order_queries/ai_candidate.py
```

A green test run is not proof that the code is correct. Compare the code with the statement as well.
