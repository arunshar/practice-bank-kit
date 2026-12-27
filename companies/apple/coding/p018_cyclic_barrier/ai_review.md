# p018 AI review card

**Task:** A team of threads works in rounds, and nobody may start the next round until the whole team has finished the current one. The module holds three barrier classes with one method, `wait()`. `CyclicBarrier` uses a condition variable, `LockOnlyBarrier` uses plain locks only, and `PollingBarrier` lets its waiters poll. It also holds the driver `run_rounds` and its JSON wrapper `run_json`. Read `question.md` for the full statement, the limits and the assumptions.

**What you have:** An AI assistant wrote `ai_candidate.py` as a complete answer to that prompt. It has the same public names as the reference solution. Nobody has reviewed it yet.

**Your job:** You have 30 minutes.

1. Read `ai_candidate.py` and compare it with `question.md`.
2. Find the problems.
3. Prove each problem with a failing input, the output you get and the output you expect. For threaded code, the input may be an exact order of steps.
4. Fix each problem in `ai_candidate.py` with the smallest change that works.
5. Say which tests were missing, and write them.

Read the code before you run the tests, because the interviewer wants to hear how you review it. A passing test suite does not prove that the code meets every requirement in `question.md`.

**Commands:** Run these from the root of the bank.

This command runs the candidate against the tests.

```
practicebank test p018 --target candidate
```

This command restores the original candidate once the card is committed.

```
git checkout -- coding/p018_cyclic_barrier/ai_candidate.py
```

**When you finish:** Compare your notes with `ai_review_answers.md`. Do not open that file earlier.
