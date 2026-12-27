# x001 AI review card

**Task:** You have `n` tasks with the labels 0 to `n - 1`, and pairs `u v` which mean that `u` must finish before `v` starts. The code must return an order that respects every pair, or report that a cycle makes this impossible. The same file also covers the text interface and the variants: several orders, every order, the number of orders, the smallest order, parallel rounds, an order checker and a cycle finder. The full statement, with the size limits and the assumptions, is in `question.md`.

**The code:** An AI assistant wrote `ai_candidate.py` as its answer to that statement. Nobody has reviewed it yet. Treat it like a pull request that you have to approve or reject.

**Your job in 30 minutes:**

1. Read `question.md`, and then read `ai_candidate.py` from top to bottom.
2. Find the problems. Check correctness, edge cases and running time against the statement.
3. Prove each problem with a failing input. Write down the output that the code gives and the output that you expected.
4. Fix each problem in `ai_candidate.py` with the smallest change that is correct.
5. Say which tests were missing, and write them.

Talk aloud while you work, as you would in the interview. Read the code before you run the tests, because the interviewer wants to see your own reasoning. A green test run does not prove that the code is right.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```bash
practicebank test x001 --target candidate
```

Restore the original candidate once the card is committed:

```bash
git checkout -- coding/x001_course_schedule/ai_candidate.py
```

The answer key is in `ai_review_answers.md`. Open it only after you finish.
