# b045 AI review card

**Task:** You get a string of digits. Put three dots into it in every way that gives a valid IPv4 address, and return all of those addresses. The file also covers the general version, where the caller chooses the number of segments and the largest allowed value. That version comes as a list, as an iterator and as a count. `question.md` has the full statement, the examples, the limits and the assumptions. Read the assumptions closely, because they define the exact results.

**The code:** An AI assistant produced `ai_candidate.py` from that statement. It has the same public functions as the reference solution. Nobody has reviewed it yet, so treat it as a pull request from a colleague.

**Your job (30 minutes):**

1. Read `ai_candidate.py` against `question.md`, and find the problems.
2. Prove each problem with a failing input. Give the output of the code and the output that you expect.
3. Fix each problem with the smallest change that works, and run the tests again.
4. Say which tests were missing, and write them.

Say your reasoning out loud as you work. When you decide that a suspicious line is correct, explain why.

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
practicebank test b045 --target candidate

# Restore the original candidate, once the card is committed.
git checkout -- coding/b045_restore_segments/ai_candidate.py
```

Do not open `solution.py`, `solution.md` or `ai_review_answers.md` until you finish.
