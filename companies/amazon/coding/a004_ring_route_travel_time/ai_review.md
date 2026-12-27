# a004 AI review card

**Task:** Hubs sit on a ring, and each edge between neighbors has its own travel time. A drone starts at hub 1 and visits a list of hubs in a fixed order. The code must return the total travel time for three versions of the problem:

- `min_delivery_time` lets the drone take the cheaper direction on each leg.
- `clockwise_delivery_time` lets the drone fly clockwise only.
- `total_query_distance` adds up the cheaper distance over a stream of independent pairs of stops.

Read `question.md` for the full statement, the limits and the assumptions.

**Situation:** An AI assistant produced `ai_candidate.py` from that prompt. The code looks finished, but nobody has reviewed it. You decide whether it can ship.

**Your job in 30 minutes:**

1. Read the code before you run anything, and write down what you suspect.
2. Find the problems. Check the results, the edge cases and the running time against the stated limits.
3. Prove each problem with a small failing input, the output that the code gives and the output that you expect.
4. Fix each problem in `ai_candidate.py` with the smallest change that is correct.
5. Say which tests were missing, and write them.

Talk through your reasoning aloud, as you would with an interviewer. Do not open `solution.py`, `solution.md` or `ai_review_answers.md` until you finish.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```bash
practicebank test a004 --target candidate
```

Restore the original candidate after your attempt, once the card is committed:

```bash
git checkout -- coding/a004_ring_route_travel_time/ai_candidate.py
```
