# m016 AI review card

**Task:** Count the runs of neighboring elements in a list of integers that add up to exactly `k`. The same file also answers three related questions: the length of the longest such run, the number of runs whose sum is a multiple of `k`, and the count for lists without negative values in constant extra memory. Read `question.md` for the full statement, the examples and the assumptions.

**Setup:** An AI assistant produced `ai_candidate.py` from that statement. It has the same four public functions as the reference solution. Treat it as a pull request from a teammate that you must approve or reject.

**Your job:** You have 30 minutes. Do these steps in order, and speak your reasoning aloud.

1. Read the code before you run anything, and say what each function promises.
2. Find the problems. Check the results, the edge cases, the error rules and the running times against `question.md`.
3. Prove each problem with a failing input. Give the expected output and the output that the code produces.
4. Fix each problem in `ai_candidate.py` with the smallest change that is correct.
5. Say which tests were missing, and write them.

Do not open `solution.py`, `solution.md` or `ai_review_answers.md` until you finish.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```
practicebank test m016 --target candidate
```

Restore the original candidate after you edit it. This works once the card is committed:

```
git checkout -- coding/m016_subarray_sum_count/ai_candidate.py
```
