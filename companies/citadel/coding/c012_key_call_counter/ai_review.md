# c012 AI review card

**Task:** The code counts how many times each key has been called. `count(key)` adds one call and returns the new number, and `peek(key)` reads the number without changing it. There are five classes: a counter for one thread, a counter with one lock, a counter that lets different keys run at the same time, a counter that several applications share through one file, and an approximate counter that holds calls back per thread. The full statement, with every variant and assumption, is in `question.md`.

**What you have:** An AI assistant produced `ai_candidate.py` from that statement. It has the same public classes and methods as the reference solution. Nobody has reviewed it yet. Treat it as a pull request from a colleague who sounds sure of the work.

**Your job, in 30 minutes:**

1. Read the statement, and then read the code before you run anything.
2. Find the problems.
3. Prove each problem with a failing input, the output that the code gives, and the output that the statement requires.
4. Fix each problem in `ai_candidate.py` with the smallest change that works.
5. Say which tests were missing, and write them.

A passing test run is not proof that the code is right. Compare the code with each rule in the statement as well.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```
practicebank test c012 --target candidate
```

Restore the original candidate once the card is committed:

```
git checkout -- coding/c012_key_call_counter/ai_candidate.py
```

**When you finish:** Compare your notes with `ai_review_answers.md`. Do not open that file earlier.
