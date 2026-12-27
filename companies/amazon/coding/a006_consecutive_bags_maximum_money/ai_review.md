# a006 AI review card

**Task:** Bags sit at every integer position of an endless number line, and a list of segments says how much money each covered bag holds. You choose `k` neighboring bags and want the largest total. The module has three functions:

- `max_window_total(k, segments)` returns the exact largest total for disjoint segments.
- `calculate_maximum_consecutive_sum(k, segments)` returns that same total modulo `10^9 + 7`.
- `max_window_total_with_overlaps(k, segments)` accepts segments that share positions, and their amounts add up.

Read `question.md` for the full statement, the limits and the assumptions. Those are the contract that the code must meet.

**What you have:** An AI assistant produced `ai_candidate.py` from that prompt. Nobody has reviewed it yet. Treat its docstrings as claims that you need to check.

**Your job in 30 minutes:**

1. Read the code and say in your own words how it works.
2. Find the problems.
3. Prove each problem with a failing input and the expected output.
4. Fix each problem in `ai_candidate.py` with the smallest change that is correct.
5. Say which tests were missing, and write them if you have time.

Talk through your reasoning as you go. Try to read the code before you run the tests. Keep `ai_review_answers.md` closed until you finish.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```bash
practicebank test a006 --target candidate
```

Restore the original candidate after your attempt. This works once the card is committed:

```bash
git checkout -- coding/a006_consecutive_bags_maximum_money/ai_candidate.py
```
