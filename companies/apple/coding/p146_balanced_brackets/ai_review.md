# p146 AI review card

**Task:** Decide whether a string of round, square and curly brackets is valid. Each closing bracket must match the most recent bracket that is still open, and nothing may stay open at the end. The file also covers the three variants and the three follow-ups that need code. `question.md` has the full statement, the examples and the assumptions. Read the assumptions closely, because they define the exact results for the variants and follow-ups.

**The code:** An AI assistant produced `ai_candidate.py` from that statement. It has the same functions as the reference solution. Nobody has reviewed it yet.

**Your job (30 minutes):**

1. Read `ai_candidate.py` against `question.md`, and find the problems.
2. Prove each problem with a failing input, the output that the code gives and the output that you expect.
3. Fix each problem with the smallest change that works.
4. Name the test that catches each problem, and say why other tests that call the same function still pass.

Say your reasoning out loud as you work. Explain why a suspicious line is correct when you decide to leave it alone.

**Suggested split:**

| Minutes | Step |
|---|---|
| 0 to 10 | Read the statement and the code, and note each suspicion before you run anything. |
| 10 to 20 | Run the tests, and write a small failing input for each problem. |
| 20 to 27 | Fix the code and run the tests again. |
| 27 to 30 | Name the catching tests and sum up. |

**Commands:** Run these from the root of the bank.

```bash
# Run the candidate against the tests.
practicebank test p146 --target candidate

# Restore the original candidate, once the card is committed.
git checkout -- coding/p146_balanced_brackets/ai_candidate.py
```

Open `ai_review_answers.md` only after you finish.
