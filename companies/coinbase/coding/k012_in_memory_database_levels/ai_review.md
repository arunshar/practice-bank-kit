# k012 AI review card

**Task:** The code is an in-memory database that grows in four levels. Levels 1 and 2 store string values by key and field, and they scan the fields of a key in order. Level 3 adds a timestamp to every call and a lifetime to some values. Level 4 has two common forms: one backs up and restores the whole database, and the other reads one field at an earlier time. The full statement, the examples and the numbered assumptions are in `question.md`. Treat the assumptions as part of the specification.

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
practicebank test k012 --target candidate

# restore the original candidate, once the card is committed
git checkout -- coding/k012_in_memory_database_levels/ai_candidate.py
```

**Rules:** Do not open `ai_review_answers.md`, `solution.py` or `solution.md` before you finish. Explain your reasoning aloud, as you would to an interviewer.
