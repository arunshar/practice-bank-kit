# t002 AI review card

**Task:** A city grid holds a home `S`, an office `D`, blocked cells `X`, and streets marked with a digit. Each digit belongs to one travel mode, and each mode has a time and a cost per block. The base function names the single mode that reaches the office fastest, and the lower total cost breaks a time tie. The other functions let the traveler switch modes for a penalty, limit the number of switches, return the whole trip, or charge for every turn. Read [question.md](question.md) for the full statement, the assumptions and the limits.

**The code:** An AI assistant wrote [ai_candidate.py](ai_candidate.py) in answer to that prompt. It has the same functions and return types as the reference. Nobody has reviewed it yet.

**Your job (30 minutes):**

1. Read the code before you run anything, and say out loud what each function assumes.
2. Find the problems.
3. Prove each problem with a failing input, the output you get and the output you expect.
4. Fix each problem with the smallest change that you can defend.
5. Say which tests were missing, and write at least one of them.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```bash
practicebank test t002 --target candidate
```

Restore the original candidate after your fixes, once the card is committed:

```bash
git checkout -- coding/t002_commute_grid/ai_candidate.py
```

**Rules:** Do not open `solution.py`, `solution.md` or `ai_review_answers.md` before you finish. A passing test run does not prove that the code is right.
