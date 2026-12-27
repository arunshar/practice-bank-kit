# d008 AI review card

**Task:** A city is an `n` by `n` grid, and each restaurant `(i, j, r, d)` adds its `d` expected deliveries to every cell within range `r`. The code must build the heatmap for square, diamond and circular ranges. It must also find the busiest cell, and it must support a live version where restaurants open and close between reads. Read `question.md` for the full statement, including the numbered assumptions.

**What you have:** An AI assistant produced `ai_candidate.py` from that prompt. It has the same public functions and class as the reference solution. Nobody has reviewed it yet.

**Your job in 30 minutes:**

1. Read the code before you run anything, and say aloud what each part should guarantee.
2. Find the problems.
3. Prove each problem with a small failing input, the output that the code gives, and the output that you expect.
4. Fix each problem with the smallest change that is correct.
5. Say which tests were missing, and write them.

A green test run does not prove that the code is correct, so compare the code with the statement as well.

**Commands:** Run these from the root of the bank.

```text
practicebank test d008 --target candidate
git checkout -- coding/d008_delivery_heatmap/ai_candidate.py
```

The first command runs the candidate against the tests. The second command restores the original candidate, and it works once the card is committed.

Keep `ai_review_answers.md` and `solution.py` closed until you finish.
