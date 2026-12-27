# h006 AI review card

**Task:** Write a parser that reads the query part of a URL and returns its parameters as a dictionary. It must handle bare keys, repeated keys, percent escapes and fragments. The file also holds `unquote`, the decoder that you would otherwise write yourself, and `parse_typed_query`, the variant with typed values. The full statement, the examples and the assumptions are in [question.md](question.md).

**What you get:** An AI assistant produced `ai_candidate.py` from that statement. It has the same public functions as the reference solution: `parse_query`, `parse_typed_query` and `unquote`. Nobody has reviewed it yet.

**Your job in 30 minutes:**

1. Read the code against the rules in `question.md` before you run anything.
2. Find the problems.
3. Prove each problem with a failing input, the output that you get and the output that you expect.
4. Fix each problem with the smallest change that works.
5. Say which tests were missing, and write them.

Talk while you work, as you would in the interview. Say what you check and why. Do not open `ai_review_answers.md`, `solution.py` or `solution.md` until you finish.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```
practicebank test h006 --target candidate
```

Restore the original candidate after you edit it. This works once the card is committed.

```
git checkout -- coding/h006_url_query_parser/ai_candidate.py
```

A green test run does not prove that the code is correct. Compare the code with every rule in the statement as well.
