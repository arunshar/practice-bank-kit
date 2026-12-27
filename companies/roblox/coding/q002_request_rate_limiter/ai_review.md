# q002 AI review card

**Task:** Build a rate limiter over a moving time window. It reads requests in time order and accepts or denies each one before it sees the next. Part 1 applies one limit to the whole stream. Part 2 applies a limit to each user and a limit to each experience at the same time. The variants accept any set of named fields, give each field its own window and cap, and handle a live stream one request at a time. The full statement is in [question.md](question.md), and its constraints and assumptions are part of the specification.

**The code:** An AI assistant produced `ai_candidate.py` from that statement. It has the same public functions and the same class as the reference solution. Nobody has reviewed it yet.

**Your job:** You have 30 minutes.

1. Read `ai_candidate.py` and compare it with the statement.
2. Find the problems.
3. Prove each problem with a failing input, and write down the expected output next to the actual output.
4. Fix each problem in `ai_candidate.py` with a small change.
5. Say which tests were missing from `test_solution.py`, and write them.

Talk aloud while you work, as you would with an interviewer. Read the code before you run the tests, because reading is the skill that this round measures. Keep `ai_review_answers.md` and `solution.py` closed until you finish.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```bash
practicebank test q002 --target candidate
```

Restore the original candidate for another attempt, once the card is committed:

```bash
git checkout -- coding/q002_request_rate_limiter/ai_candidate.py
```
