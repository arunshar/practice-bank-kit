# s006 AI review card

**Task:** You get a list of closed intervals in any order. `merge_intervals` combines the ones that overlap and returns the result sorted by start. Two variants report overlaps: `overlapping_intervals` returns the original intervals that overlap another one, and `overlapping_ranges` returns the merged ranges that came from two or more originals. `question.md` has the full statement, the examples, the limits and the assumptions. Read the assumptions closely, because they define the exact results.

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
practicebank test s006 --target candidate

# Restore the original candidate, once the card is committed.
git checkout -- coding/s006_merge_intervals/ai_candidate.py
```

The number of failing tests says nothing about the number of problems in the code.

Open `ai_review_answers.md` only after you finish.
