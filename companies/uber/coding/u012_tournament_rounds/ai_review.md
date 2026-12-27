# u012 AI review card

**Task:** Simulate a knockout tournament in which neighbors play and the winners close up the gaps. The code must return the survivors of each round, or the full match log by original player index. It must also build starting orders for any number of players and play rounds in groups. Read `question.md` for the full statement, including its list of assumptions.

**The code:** An AI assistant produced `ai_candidate.py` from that statement. It has the same public functions as `solution.py`. Treat it as a pull request that you must approve or fix.

**Your job in 30 minutes:**

1. Read `ai_candidate.py` against the statement before you run anything.
2. Find the problems.
3. Prove each problem with a small failing input and the expected output.
4. Fix each problem with the smallest change that you can defend.
5. Say which tests were missing, and write them.

Talk aloud while you work, because the interviewer wants to hear how you check code that you did not write. A green test run is not proof that the code is right.

**Commands:** Run these from the root of the bank.

```text
practicebank test u012 --target candidate
git checkout -- coding/u012_tournament_rounds/ai_candidate.py
```

The first command runs the candidate against the tests. The second command restores the original candidate once this card is committed, so you can practice again.

Do not open `ai_review_answers.md`, `solution.md` or `solution.py` until you finish.
