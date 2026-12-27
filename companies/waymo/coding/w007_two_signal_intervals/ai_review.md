# w007 AI review card

**Task:** A vehicle records two on/off signals as timestamped events. The code stores each signal, and it reports every maximal half-open interval inside a query range where a condition on the two values holds. The default condition is "both are on", and the caller can pass another one. Two helpers extend this to k signals and to a minimum interval length. Read `question.md` for the full statement, the assumptions and the exact names.

**The code:** An AI assistant produced `ai_candidate.py` from that statement. It has the same public names as the task asks for. Treat it as a pull request that you must approve or reject.

**Your job, in 30 minutes:**

1. Read the code and say aloud what each part promises.
2. Find the problems.
3. Prove each problem with a failing input. Write down the output you get and the output you expect.
4. Fix each problem with the smallest change that is correct.
5. Say which tests were missing, and write at least one of them.

Read the code before you run the tests. The tests may not show everything, so a green run does not finish the review.

**Commands:** Run these from the root of the bank.

```bash
practicebank test w007 --target candidate                                       # run the candidate against the tests
git checkout -- coding/w007_two_signal_intervals/ai_candidate.py   # restore the original candidate once the card is committed
```

Keep `ai_review_answers.md` closed until you have finished.
