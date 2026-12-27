# u007 AI review card

**Task:** Given an integer array and a limit, find the length of the longest block of neighbouring elements whose largest and smallest values differ by at most the limit. The file also covers three variants. They return the length at every right end, the bounds of the longest window, and the answer for values that arrive one at a time. The full statement, with its examples, variants and assumptions, is in [question.md](question.md).

**Setting:** An AI assistant produced `ai_candidate.py` as its answer to that statement. It uses the same function and class names as the exercise. Treat it as a pull request from a colleague who sounds confident.

**Your job in 30 minutes:**

1. Read the whole file before you run anything, and say aloud what each part promises.
2. Find the problems. Check every function against the statement, including its variants and assumptions, and check that the claimed costs are true.
3. Prove each problem with a small failing input. Write down the output you get and the output you expect. If a problem is about cost, give a measurement.
4. Fix each problem with the smallest change that is correct, and run the tests again.
5. Say which tests were missing, and write them.

**Commands:** Run these from the root of the bank.

```bash
practicebank test u007 --target candidate
git checkout -- coding/u007_longest_bounded_difference/ai_candidate.py
```

The first command runs the candidate against the tests. The second command restores the original candidate once the card is committed.

**Before you look at the answers:** A green test run does not prove that the code is right, and unusual code is not always wrong. Decide for yourself when the review is done, and then open `ai_review_answers.md`.
