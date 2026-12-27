# s025 AI review card

**Task:** Each employee works one shift, and both endpoints belong to the shift. Find the size of the largest team in which one member, the core, has a shift that overlaps the shift of every other member. The module also covers three variants: naming the core and the members, asking the core to share a minimum amount of time with each member, and asking for one moment at which the whole team is present. Read `question.md` for the full statement, and treat its limits, variants and assumptions as the specification.

**Situation:** An AI assistant produced `ai_candidate.py` from that statement. The code looks finished, and nobody has reviewed it yet. You decide whether it can ship.

**Your job in 30 minutes:**

1. Read the code and compare it with the statement.
2. Find the problems.
3. Prove each problem with a failing input and the expected output.
4. Fix each problem in `ai_candidate.py` with the smallest change that is correct.
5. Say which tests were missing, and write them if time allows.

Speak your reasoning aloud, as you would with an interviewer. Read the code before you run the tests, because a passing test does not prove that the code is right.

**Commands:** Run these from the root of the bank.

```text
practicebank test s025 --target candidate
git checkout -- coding/s025_largest_overlap_team/ai_candidate.py
```

The first command runs the candidate against the existing tests. The second one restores the original candidate, and it works once the card is committed.

**After the attempt:** Open `ai_review_answers.md` only when your time is up.
