# u130 AI review card

**Task:** You get a list of words that somebody sorted by the dictionary order of an unknown alphabet. Recover an order of the letters that agrees with the list, or report that no such order exists. The file also covers the variants: a check of a known order, a second method for the base problem, the smallest order, the number of valid orders, an explanation of a failure, and a separate failure value. `question.md` has the full statement, the examples and the assumptions. Read the assumptions closely, because they define the exact results for the edge cases.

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
practicebank test u130 --target candidate

# Restore the original candidate, once the card is committed.
git checkout -- coding/u130_unknown_alphabet_order/ai_candidate.py
```

The random test reports every failing word list as a separate failure, so the output can be long. Its failure count says nothing about the number of problems in the code.

Open `ai_review_answers.md` only after you finish.
