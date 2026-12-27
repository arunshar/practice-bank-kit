# a014 AI review card

**Task:** A map is a grid of land (`1`) and water (`0`), and land cells connect up, down, left and right. The code must answer questions about the islands on the map:

- `count_islands`, `largest_island_area` and `count_and_largest_area` answer for a full grid.
- `count_islands_from_text` reads the map from text and returns the count.
- `IslandStream` receives the map one row at a time. It reports the count and the largest area for the rows received so far, and it may not store the whole map.

Read `question.md` for the full statement, the limits and the assumptions.

**Situation:** An AI assistant produced `ai_candidate.py` from that prompt. The code looks finished, but nobody has reviewed it. You decide whether it can ship.

**Your job in 30 minutes:**

1. Read the code before you run anything, and write down what you suspect.
2. Find the problems. Check the results, the edge cases and the cost claims.
3. Prove each problem with a small failing input, the output that the code gives and the output that you expect.
4. Fix each problem in `ai_candidate.py` with the smallest change that is correct.
5. Say which tests were missing, and write them.

Talk through your reasoning aloud, as you would with an interviewer. Do not open `solution.py`, `solution.md` or `ai_review_answers.md` until you finish.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```bash
practicebank test a014 --target candidate
```

Restore the original candidate after your attempt, once the card is committed:

```bash
git checkout -- coding/a014_islands_count_and_area/ai_candidate.py
```
