# j005 AI review card

**Task:** The program is a request router for data centers around the world. It reads one text command per line. It registers data centers, changes their health, prints great-circle distances, and routes each client request to a healthy data center that still has room. It prints one output line per command, and a bad command prints `ERROR` and changes nothing. The candidate also covers both practice variants, which are exact ranking and `RELEASE`. The full statement, the assumptions and the required names are in `question.md`.

**The code:** An AI assistant produced `ai_candidate.py` from that prompt. The code reads well, but nobody has reviewed it.

**Your job (30 minutes):**

1. Read `question.md`, and then read `ai_candidate.py` from top to bottom before you run anything.
2. Find the problems.
3. Prove each problem with a failing input. Write down the output you get and the output you expect.
4. Fix each problem in `ai_candidate.py` with the smallest change that works.
5. Say which tests were missing, and write them.

**Rules:** Do not open `solution.py`, `solution.md` or `ai_review_answers.md` before you finish. Talk through your reasoning aloud, as you would with an interviewer. A passing test run does not prove that the code is correct, so compare the code with the statement as well.

**Commands:** Run these from the top folder of the bank.

Run the candidate against the tests:

```
practicebank test j005 --target candidate
```

Restore the original candidate for another attempt, once the card is committed:

```
git checkout -- coding/j005_data_center_request_router/ai_candidate.py
```

When you finish, compare your notes with `ai_review_answers.md`.
