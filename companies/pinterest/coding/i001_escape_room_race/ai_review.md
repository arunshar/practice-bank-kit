# i001 AI review card

**Task:** Players race through a row of rooms, one room at a time. The code must move a player, count the people in a room, and list the best `k` players. A higher room ranks first, and an earlier arrival ranks first inside one room. The file also covers two alternative designs, a version with named players, and a short version with headcounts only. Read `question.md` for the full statement, the time bounds, the variants and the assumptions.

**What you have:** An AI assistant produced `ai_candidate.py` from that statement. It has the same public classes as the reference solution. Nobody has reviewed it yet.

**Your job in 30 minutes:**

1. Read `ai_candidate.py` and compare it with every rule and every time bound in `question.md`.
2. Find the problems. Write down your suspicions before you run any test.
3. Prove each problem with a failing input, and give the expected output next to the actual output. Name the rule in `question.md` that it breaks.
4. Fix each problem with the smallest change that you can defend.
5. Say which tests were missing, and write at least one of them.

Keep `solution.py`, `solution.md` and `ai_review_answers.md` closed until you finish.

**Commands:** Run these from the root of the bank.

```
practicebank test i001 --target candidate
git checkout -- coding/i001_escape_room_race/ai_candidate.py
```

The first command runs the candidate against the tests. The second command restores the original candidate, and it works once the card is committed. A green test run does not prove that the review is complete.
