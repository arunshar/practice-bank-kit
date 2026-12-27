# w013 AI review card

**Task:** An array holds unsigned 16-bit values. The code reports each value that occurs and its count, from the smallest value to the largest, without a hash table. It also counts only the first part of a buffer, handles 32-bit values, and turns a full input text into the output text. The full statement, with every assumption, is in [question.md](question.md).

**Situation:** An AI assistant produced [ai_candidate.py](ai_candidate.py) from that statement. It covers the base problem and variants 2 and 3. Nobody has reviewed it yet, and you decide whether it can be merged.

**Your job in 30 minutes:**

1. Read the code before you run anything, and compare it with the rules in the statement.
2. Find the problems.
3. Prove each problem with a small failing input, and write down the expected output and the actual output.
4. Fix each problem in `ai_candidate.py` with the smallest change that works.
5. Say which tests were missing, and write them.

Talk while you work, as you would in the interview. Do not open `solution.py`, `solution.md` or `ai_review_answers.md` until you finish.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```
practicebank test w013 --target candidate
```

Restore the original candidate for another attempt, once the card is committed:

```
git checkout -- coding/w013_value_counts_16_bit/ai_candidate.py
```

A green test run does not prove that the code is correct, so check the statement as well as the tests.
