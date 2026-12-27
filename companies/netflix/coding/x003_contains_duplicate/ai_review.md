# x003 AI review card

**Task:** The code works on a list of show names or numbers and decides whether something repeats. The base function looks for any repeated name, and a second function reads the same problem from text. The variants add a limit on how far apart two positions may be, a limit on how much two values may differ, or both. One variant returns the matching pair of positions, one accepts real numbers, and one uses the value limit alone. The full statement, with every rule and assumption, is in [question.md](question.md).

**What you have:** An AI assistant produced [ai_candidate.py](ai_candidate.py) from that statement. It has the same functions as the reference solution. Nobody has reviewed it yet.

**Your job:** You have 30 minutes. Work through these steps and talk aloud as you go.

1. Read the code against the statement before you run anything.
2. Find the problems.
3. Prove each problem with a small failing input, and give the expected output.
4. Fix each problem with the smallest change that you can defend.
5. Say which tests were missing, and write them.

**Commands:** Run these from the top folder of the bank.

Run the candidate against the tests:

```
practicebank test x003 --target candidate
```

Restore the original candidate after your practice, once the card is committed:

```
git checkout -- coding/x003_contains_duplicate/ai_candidate.py
```

**Rules:** Do not open `solution.py`, `solution.md` or `ai_review_answers.md` until your time is up. A green test run does not prove that the code is correct, so keep checking the code against the statement.
