# u001 AI review card

An AI assistant wrote `ai_candidate.py` as its answer to this question. You are the reviewer, and you decide whether the code can ship.

**Task:** Build a parking lot with several levels, where each level is a fixed row of bike and car slots. Motorcycles, cars and buses follow different rules about which slots they use and how many. The same file also holds a lot that is keyed on license plates, and a garage with tickets, hourly fees and an entry and exit log. The full statement is in `question.md`. Read its rules, assumptions, variants and follow-ups before you judge the code, because all of them are in scope.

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
practicebank test u001 --target candidate
```

This command restores the original candidate after you have edited it. It works once the card is committed.

```
git checkout -- coding/u001_parking_lot/ai_candidate.py
```

**Rules:** Do not open `solution.py`, `solution.md` or `ai_review_answers.md` until your time is up. You may read `test_solution.py`.
