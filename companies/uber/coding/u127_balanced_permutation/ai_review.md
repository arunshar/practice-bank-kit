# u127 AI review card

**Task:** You get a permutation of 1 to `n`. For each `k`, decide whether the values 1 to `k` sit next to each other in one contiguous block, in any order. Return the `n` decisions as a string of `0` and `1` characters. The file also covers four variants. The first reports the blocks as index pairs, the second uses constant extra memory, the third accepts repeated values, and the fourth counts steps for a row of lights. `question.md` has the full statement, the examples and the assumptions. Read the assumptions closely, because they define the exact results for the edge cases.

**The code:** An AI assistant produced `ai_candidate.py` from that statement. It has the same public functions as the reference solution. Nobody has reviewed it yet.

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
practicebank test u127 --target candidate

# Restore the original candidate, once the card is committed.
git checkout -- coding/u127_balanced_permutation/ai_candidate.py
```

The number of failing tests says nothing about the number of problems in the code.

Open `ai_review_answers.md` only after you finish.
