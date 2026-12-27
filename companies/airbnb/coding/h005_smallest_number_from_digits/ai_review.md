# h005 AI review card

**Task:** You get decimal digits, either as a list or as an integer. The code must build the smallest number from them and return it as a string. An optional lower bound sets the least value that is allowed. Three related functions cover a strictly greater bound, results that may start with zeros, and the next larger integer with the same digits. Read [question.md](question.md) for the full statement, the examples and the assumptions.

**Situation:** An AI assistant produced [ai_candidate.py](ai_candidate.py) from that statement. It looks finished, but nobody has reviewed it yet.

**Your job (30 minutes):**

1. Read the code and compare it with every rule in question.md.
2. Find the problems.
3. Prove each problem with a failing input, the output that the code gives, and the output that you expect.
4. Fix each problem in ai_candidate.py with the smallest change that works.
5. Say which tests were missing, and write them.

Talk while you read, as you would with an interviewer. Try to find problems by reading before you run the tests. A green test run does not prove that the code meets the statement.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```
practicebank test h005 --target candidate
```

Restore the original candidate, once this card is committed:

```
git checkout -- coding/h005_smallest_number_from_digits/ai_candidate.py
```

Open ai_review_answers.md only after your timed attempt.
