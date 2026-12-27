# k003 AI review card

**Task:** The code is an in-memory bank that grows in four levels. Level 1 opens accounts and moves money between them. Level 2 ranks the users by how much they have spent. Level 3 adds a clock and payments that run at a planned time. Level 4 merges two users into one and returns the payment history of a user. The variants add a time on every operation and three rules for the old ids after a merge. The full statement, the examples, the constraints and the numbered assumptions are in `question.md`. Treat all of them as part of the specification.

**Situation:** An AI assistant produced `ai_candidate.py` from that statement. It has the same public API as the reference solution. The author wants to merge it, and you are the reviewer.

**Your job in 30 minutes:**
1. Read the code before you run anything, and say what each part is meant to do.
2. Find the problems.
3. Prove each problem with a failing input, the output that the code gives and the output that the specification requires.
4. Fix each problem with the smallest change that is correct.
5. Say which tests were missing, and write them.

A green test run does not prove that the code is right, so compare the code with the statement as well.

**Commands:** Run these from the root of the bank.

```bash
# run the candidate against the tests
practicebank test k003 --target candidate

# restore the original candidate, once the card is committed
git checkout -- coding/k003_banking_system_levels/ai_candidate.py
```

**Rules:** Do not open `ai_review_answers.md`, `solution.py` or `solution.md` before you finish. Explain your reasoning aloud, as you would to an interviewer.
