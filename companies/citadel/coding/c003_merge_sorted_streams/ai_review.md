# c003 AI review card

**Task:** The program merges k inputs that are already sorted in ascending order. It has three parts.

- `MergedStream` wraps several `Stream` objects and behaves as one ascending stream. `merge_sorted(lists)` uses it to return one merged list.
- `merge_by_timestamp(feeds, combine)` returns one combined value for each distinct timestamp.
- `absolute_prices(feeds)` plays every price change in order and returns the running price after each event.

Read `question.md` for the full statement, the tie rules and the assumptions. State the time and space costs that you expect before you read the code.

**The code:** An AI assistant produced `ai_candidate.py` in answer to that statement. Treat it as a pull request from a colleague. The docstrings are claims, and you should check them.

**Your job in 30 minutes:**

1. Read `ai_candidate.py` and find the problems.
2. Prove each problem with a failing input, and give the expected output beside the actual output. For a cost problem, give an input size and a measurement or an operation count.
3. Fix each problem in `ai_candidate.py` with the smallest change that you can defend.
4. Say which tests were missing from `test_solution.py`, and write them.

Talk while you work, because the interviewer grades how you reason as well as what you find. Do not open `solution.py`, `solution.md` or `ai_review_answers.md` until you finish.

**Commands:** Run these from the root of the bank.

```bash
# run the candidate against the tests
practicebank test c003 --target candidate

# restore the original candidate, once this card is committed
git checkout -- coding/c003_merge_sorted_streams/ai_candidate.py
```
