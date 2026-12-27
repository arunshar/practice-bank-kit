# p014 AI review card

**Task:** A field is a grid of plants, where `1` is infected and `0` is healthy. On each day, a healthy plant falls sick when at least `k` of its 8 neighbors are already infected, and all infections of one day happen at the same moment. The code must return the number of days until nothing changes, return a table with the day on which each plant falls sick, and count the days for a huge field that is given only by its infected cells. The full statement, with the variants and assumptions, is in `question.md`.

**The code:** An AI assistant produced `ai_candidate.py`. It has the same public functions as the task asks for. Nobody has reviewed it yet.

**Your job:** You have 30 minutes. Work through these steps and talk aloud as you go.

1. Read the code before you run anything, and say what each part should guarantee.
2. Find the problems.
3. Prove each one with a failing input, the result you get and the result you expect.
4. Fix each one with the smallest change that is correct, and run the tests again.
5. Say which tests were missing, and write them.

**Commands:** Run these from the root of the bank.

```bash
# Run the candidate against the tests.
practicebank test p014 --target candidate

# Restore the original candidate once the card is committed.
git checkout -- coding/p014_plant_infection_days/ai_candidate.py
```

**Rules:** Do not open `solution.py`, `solution.md` or `ai_review_answers.md` until you finish. A green test run does not prove that the code is correct, so keep checking the code against the statement and its own docstrings.
