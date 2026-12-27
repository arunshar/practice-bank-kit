# u015 AI review card

An AI assistant wrote `ai_candidate.py` as its answer to this question. You are the reviewer, and you decide whether the code can ship.

**Task:** Build a counter that forgets. Each copy of an element that is added stays live for a fixed number of seconds, and the counter reports the live copies of one element or of all elements. The same file also holds a version for a very high input rate, and a version that reads its own clock and serves many threads. The full statement is in `question.md`. Read its constraints, variants, follow-ups and assumptions before you judge the code, because all of them are in scope.

**Your job, in 30 minutes:**

1. Read `ai_candidate.py` from top to bottom, and say what each class is responsible for.
2. Find the problems. Compare the code with the written rules, and do not rely on the test run alone.
3. Prove each problem with a small failing input. Write down the output that you get and the output that the statement requires.
4. Fix each problem with the smallest change that is correct, and run the tests again.
5. Say which tests were missing, and write at least one of them.

Talk while you work, as you would in the interview. State what you suspect before you run anything.

**Commands:** Run these from the root of the bank.

This command runs the candidate against the tests:

```
practicebank test u015 --target candidate
```

This command restores the original candidate after you have edited it. It works once the card is committed.

```
git checkout -- coding/u015_expiring_counter/ai_candidate.py
```

**Rules:** Do not open `solution.py`, `solution.md` or `ai_review_answers.md` until your time is up. You may read `test_solution.py`.
