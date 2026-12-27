# a007 AI review card

**Task:** You get a delivery map as a grid of warehouses, drop-offs, blocked cells and open cells. The main function adds up the distance from each drop-off to its nearest warehouse, and it returns -1 when some drop-off cannot reach one. The module also answers three related questions. It finds the fewest steps between two cells, it counts the minutes until every orange rots, and it reports the chosen warehouse for each drop-off. Read `question.md` for the full statement, the limits and the assumptions.

**Situation:** An AI assistant produced `ai_candidate.py` from that statement. A teammate wants to merge it, and you are the reviewer.

**Your job in 30 minutes:**

1. Read the code and check it against every rule in `question.md`.
2. Find the problems.
3. Prove each problem with a failing input, and state the expected output next to the actual one.
4. Fix each problem in `ai_candidate.py` with the smallest change that works.
5. Say which tests were missing, and write them if time allows.

Read the code before you run the tests, because the interviewer wants to hear how you reason about it. Passing tests do not prove that the code is right. Keep `ai_review_answers.md` closed until you finish.

**Commands:** Run these from the root of the bank.

```bash
# Run the candidate against the tests.
practicebank test a007 --target candidate

# Restore the original candidate once the card is committed.
git checkout -- coding/a007_warehouse_delivery_distances/ai_candidate.py
```
