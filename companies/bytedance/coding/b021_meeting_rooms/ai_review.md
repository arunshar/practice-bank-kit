# b021 AI review card

**Task:** You get a list of meetings in any order, and each one is a pair `[start, end]`. The code answers three questions about them. It says whether one person can attend every meeting, it finds the fewest rooms that hold all the meetings, and it finds which room is used most when the number of rooms is fixed. The file also covers the two variants and the first follow-up. `question.md` has the full statement, the examples and the assumptions. Read the whole statement closely, because its rules define the exact results.

**The code:** An AI assistant produced `ai_candidate.py` from that statement. It has the same functions as the reference solution. Nobody has reviewed it yet.

**Your job (30 minutes):**

1. Read `ai_candidate.py` against `question.md`, and find the problems.
2. Prove each problem with a failing input, the output that the code gives and the output that you expect.
3. Fix each problem with the smallest change that works.
4. Say which tests were missing, and write them.

Say your reasoning out loud as you work. Explain why a suspicious line is correct when you decide to leave it alone.

**Suggested split:**

| Minutes | Step |
|---|---|
| 0 to 10 | Read the statement and the code, and note each suspicion before you run anything. |
| 10 to 20 | Run the tests, and write a small failing input for each problem. |
| 20 to 27 | Fix the code and run the tests again. |
| 27 to 30 | Name the missing tests and sum up. |

**Commands:** Run these from the root of the bank.

```bash
# Run the candidate against the tests.
practicebank test b021 --target candidate

# Restore the original candidate, once the card is committed.
git checkout -- coding/b021_meeting_rooms/ai_candidate.py
```

Open `ai_review_answers.md` only after you finish.
