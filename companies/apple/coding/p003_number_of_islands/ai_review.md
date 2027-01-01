# p003 AI review card

**Task:** The map is a grid of the strings `'1'` (land) and `'0'` (water). Land cells that touch up, down, left or right form one island. The code must count the islands of a fixed map with a graph search, and count them again with only a union-find class. For the second problem, it must report the count after each step when land appears one cell at a time. The full statement, with the variants and assumptions, is in `question.md`.

**The code:** An AI assistant produced `ai_candidate.py`. It has the same public functions and class as the task asks for. Nobody has reviewed it yet.

**Your job:** You have 30 minutes. Work through these steps and talk aloud as you go.

1. Read the code before you run anything, and say what each part should guarantee.
2. Find the problems.
3. Prove each one with a small failing input, the output you get and the output you expect.
4. Write your own test for each one before you open `test_solution.py`.
5. Fix each one with the smallest change that is correct, and run the tests.

**Commands:** Run these from the root of the bank.

```bash
# Run the candidate against the tests.
practicebank test p003 --target candidate

# Restore the original candidate once the card is committed.
git checkout -- coding/p003_number_of_islands/ai_candidate.py
```

**Rules:** Do not open `solution.py`, `solution.md` or `ai_review_answers.md` until you finish. A green test run does not prove that the code is correct, so keep checking the code against the statement and its own docstrings.
