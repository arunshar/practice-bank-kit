# b009 AI review card

**Task:** Given an integer array and a window size `k`, return the largest value in every group of `k` neighbouring elements, from left to right. The module also holds the practice variants: the minimum of each window, a streaming version, and a version that uses only plain arrays. The full statement, the examples and the edge-case rules are in `question.md`.

**The code:** An AI assistant produced `ai_candidate.py` from that prompt. It has the same public API as the reference solution. Nobody has reviewed it yet, so treat it as a pull request from a colleague whose work you have not seen before.

**Your job (30 minutes):**

1. Read `ai_candidate.py` from top to bottom before you run anything. Write down what each function promises.
2. Find the problems.
3. Prove each problem with a small failing input. State the output that the code gives and the output that is correct.
4. Fix each problem with the smallest change that is correct, and run the tests again.
5. Say which tests were missing, and write them.

Speak your reasoning aloud, as you would in the real round. Do not open `solution.py`, `solution.md` or `ai_review_answers.md` until you finish.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```
practicebank test b009 --target candidate
```

Restore the original candidate after you edit it. This works once the card is committed:

```
git checkout -- coding/b009_window_max/ai_candidate.py
```

**Before you stop:** A green test run shows only that the existing tests pass. Check the code against the statement in `question.md` as well.
