# p013 AI review card

**Task:** A store has weekly opening hours, and the code must say whether it is open at a given day, hour and minute. The hours can hold several windows on a day, days with no windows, and late windows that end on the next day, including Sunday into Monday. The same class must also accept different hours for each day, find the next time the store is open, and list the open stretches of the whole week. The full statement, with the variants and assumptions, is in `question.md`.

**The code:** An AI assistant produced `ai_candidate.py`. It has the same public class and methods as the task asks for. Nobody has reviewed it yet.

**Your job:** You have 30 minutes. Work through these steps and talk aloud as you go.

1. Read the code before you run anything, and say what each part should guarantee.
2. Find the problems.
3. Prove each one with a small failing input, the output you get and the output you expect.
4. Fix each one with the smallest change that is correct, and run the tests again.
5. Say which tests were missing, and write them.

**Commands:** Run these from the root of the bank.

```bash
# Run the candidate against the tests.
practicebank test p013 --target candidate

# Restore the original candidate once the card is committed.
git checkout -- coding/p013_store_open_hours/ai_candidate.py
```

**Rules:** Do not open `solution.py`, `solution.md` or `ai_review_answers.md` until you finish. A green test run does not prove that the code is correct, so keep checking the code against the statement and its own docstrings.
