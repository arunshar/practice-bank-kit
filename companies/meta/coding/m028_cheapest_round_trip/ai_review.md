# m028 AI review card

**Task:** The code works with two price lists for the same run of days. It picks a day to fly out and a later day to fly home, so that the total price is as low as possible, and it applies two tie rules. It has a quadratic version and a linear version of this search. It also has a variant that returns only the cost and a variant that limits the length of the stay. Read `question.md` for the full statement, the examples and the assumptions.

**What you have:** An AI assistant produced `ai_candidate.py` from that statement. It has the same functions as the reference solution. Nobody has reviewed it yet.

**Your job (30 minutes):**

1. Read `ai_candidate.py` and explain each function aloud, as you would to an interviewer.
2. Find the problems.
3. Prove each problem with a small failing input. State the output that you get and the output that you expect.
4. Fix each problem with the smallest change that is correct.
5. Say which tests were missing, and write them.

Treat a green test as evidence and not as proof. Check the code against the statement as well as against the tests.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```bash
practicebank test m028 --target candidate
```

Restore the original candidate after you edit it. This works once the card is committed:

```bash
git checkout -- coding/m028_cheapest_round_trip/ai_candidate.py
```

Do not open `ai_review_answers.md`, `solution.py` or `solution.md` before the 30 minutes are over.
