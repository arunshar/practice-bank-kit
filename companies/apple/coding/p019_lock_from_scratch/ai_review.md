# p019 AI review card

**Task:** Write a lock without using any lock or other synchronization tool from a library. The module holds `BasicLock`, which supports a timeout, and four variants: a lock in arrival order, a lock that its holder may take again, a lock for two threads, and a lock for a fixed number of threads. Read `question.md` for the full statement, the rule of each class and the assumptions.

**Situation:** An AI assistant produced `ai_candidate.py` from that statement. The code looks finished, and nobody has reviewed it yet.

**Your job in 30 minutes:**

1. Read the code and compare each class with its rule in `question.md`.
2. Find the problems.
3. Prove each problem with a failing input, the output that the code gives and the expected output. If a problem depends on timing, the input is the order in which the threads run their steps.
4. Fix each problem in `ai_candidate.py` with the smallest change that is correct.
5. Say which tests were missing, and write them.

Speak your reasoning aloud, as you would with an interviewer. Read the code before you run the tests, because the round scores how you review. A green test run does not prove that the code is correct.

**Commands:** Run these from the root of the bank.

```
practicebank test p019 --target candidate
git checkout -- coding/p019_lock_from_scratch/ai_candidate.py
```

The first command runs the candidate against the tests. The second command restores the original candidate once the card is committed, and it discards your edits.

**After you finish:** Compare your findings with `ai_review_answers.md`. Do not open that file earlier.
