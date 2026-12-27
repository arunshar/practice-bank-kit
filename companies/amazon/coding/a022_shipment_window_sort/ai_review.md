# a022 AI review card

**Task:** A queue holds shipments with the labels 1 to `n`, each used once. You must pick one window of `window_size` neighboring positions and sort the labels inside it in ascending order. The code must give the answer in several forms:

- `maximize_shipment_order` returns the lexicographically largest list that one such sort can give.
- `best_window_start` returns the smallest 1-based start of a window that gives this largest list.
- `minimize_shipment_order` returns the lexicographically smallest list under the same operation.
- `maximize_order_with_repeats` solves the first task for any integers, including equal ones.
- `best_window_starts_for_all_sizes` answers `best_window_start` for every window size in one call.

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
practicebank test a022 --target candidate
```

Restore the original candidate after your attempt, once the card is committed:

```bash
git checkout -- coding/a022_shipment_window_sort/ai_candidate.py
```
