# u017 AI review card

**Task:** You walk along an array of scores from the first index to the last. Every move goes right by 1 or by a prime number that ends in 3, and you collect the score of each index that you land on. The code must return the largest total, and a second function must also return the visited indices. A third function solves a variant: a jump must have a prime length that is at most the value at the current index, and the question is whether the last index can be reached. The full statement, with its limits, examples and assumptions, is in [question.md](question.md).

**Setting:** An AI assistant produced `ai_candidate.py` as its answer to that statement. It has the same public functions as `solution.py`. Treat it as a pull request that you must approve or fix.

**Your job in 30 minutes:**

1. Read the whole file before you run anything, and say aloud what each function promises.
2. Find the problems. Check every function against the statement, its limits and its assumptions.
3. Prove each problem with a failing input. Write down the output you get and the output you expect.
4. Fix each problem with the smallest change that is correct, and run the tests again.
5. Say which tests were missing, and write them.

**Commands:** Run these from the root of the bank.

```bash
practicebank test u017 --target candidate
git checkout -- coding/u017_prime_step_jump_game/ai_candidate.py
```

The first command runs the candidate against the tests. The second command restores the original candidate once the card is committed.

**Before you look at the answers:** A green test run does not prove that the code is right, and unusual code is not always wrong. Do not open `ai_review_answers.md`, `solution.md` or `solution.py` until your review is done.
