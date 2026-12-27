# d009 AI review card

**Task:** You get a list of daily totals and a run length. The code must find the run of exactly that many consecutive days with the largest sum, and it must return the start day counted from 1. The file also covers the five variants (all tied starts, dated rows, a live feed, SQL and a run of any length) and the follow-up where a run may last longer. Read `question.md` for the full statement, the assumptions and the tie rules.

**Situation:** An AI assistant produced `ai_candidate.py` from that statement. The code has not been reviewed. You own the decision to merge it.

**Your job in 30 minutes:**

1. Read the code before you run anything, and write down what you suspect.
2. Find the problems. Check correctness, edge cases, input validation and running time.
3. Prove each problem with a small failing input and the expected output.
4. Fix each problem with the smallest change that works.
5. Say which tests were missing, and write at least one of them.

Talk aloud as you work, as you would in the interview. A passing test run does not prove that the code is right.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```
practicebank test d009 --target candidate
```

Restore the candidate after you edit it, once the card is committed:

```
git checkout -- coding/d009_best_order_window/ai_candidate.py
```

**Answer key:** The answers are in `ai_review_answers.md`. Open that file only after you finish.
