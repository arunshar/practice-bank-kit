# f003 AI review card

**Task:** An office grid holds bathrooms, desks and empty cells. For every desk, compute the number of steps to its nearest bathroom. The code also covers the variants and coded follow-ups: grids with obstacles, in-place distances, one shortest path between two cells, distance problems on a line, a stream that reports final answers, and two ways to match people with cakes. Read [question.md](question.md) for the full statement, including the examples, the assumptions and the tie rules.

**What you get:** An AI assistant produced `ai_candidate.py` as its answer to this task. Nobody has reviewed it yet.

**Your job, in 30 minutes:**

1. Read the code and compare it with the rules in `question.md`.
2. Find the problems.
3. Prove each problem with a failing input, and write down the expected output.
4. Fix each problem with a small change.
5. Say which tests were missing.

Talk while you work, as you would in the interview. Do not open `ai_review_answers.md` or `solution.py` before you finish.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```bash
practicebank test f003 --target candidate
```

Restore the original candidate once the card is committed:

```bash
git checkout -- coding/f003_nearest_bathroom_for_desks/ai_candidate.py
```

The restore command discards your fixes. Copy the file to another place first if you want to keep a copy.
