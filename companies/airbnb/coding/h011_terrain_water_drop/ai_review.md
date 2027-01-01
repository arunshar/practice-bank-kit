# h011 AI review card

**Task:** You get the ground height of every column of a terrain. The code must draw the terrain as text, and it must simulate units of water that fall on one column, one unit at a time. Each unit tries the left side, then the right side, and otherwise it stays where it fell. Three variants go with it. In the first one, a unit takes the side with the lower place. In the second one, the terrain has no end walls, so water can be lost. The third one must give the same answer as the simulation for very large amounts of water. The full statement, with the exact flow rule and the assumptions, is in `question.md`.

**The code:** An AI assistant produced `ai_candidate.py` from that statement. It has the same public functions as the reference solution. Nobody has reviewed it yet.

**Your job:** You have 30 minutes, and you should talk through your reasoning as you work.

1. Read the code and compare it with every rule in `question.md`.
2. Find the problems.
3. Prove each problem with a failing input, the output that the code gives, and the output that it should give.
4. Fix each problem with the smallest change that you can defend.
5. Say which tests were missing, and write at least one of them.

Read the code before you run the tests. A passing test suite does not prove that the code is right. Keep `solution.py`, `solution.md` and `ai_review_answers.md` closed until you finish.

**Commands:** Run these from the root of the bank.

This command runs the candidate against the tests:

```bash
practicebank test h011 --target candidate
```

This command restores the original candidate once the card is committed:

```bash
git checkout -- coding/h011_terrain_water_drop/ai_candidate.py
```
