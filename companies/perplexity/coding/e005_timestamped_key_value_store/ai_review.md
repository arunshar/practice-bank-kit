# e005 AI review card

**Task:** Build in-memory stores that answer reads about any point in time. `TimestampedStore` supports `set`, `get`, `delete` and `restore`, and its changes arrive in time order. `BackfillStore` offers the same operations, but its changes may arrive in any time order. `BankLedger` keeps signed account records that may also arrive late. The full statement, with the rules and the limits, is in `question.md`.

**The code:** An AI assistant produced `ai_candidate.py` from that statement. Nobody has reviewed it yet.

**Your job (30 minutes):**

1. Read the code and compare it with the statement, including the constraints and the assumptions.
2. Find the problems.
3. Prove each problem with a failing input. Write down the expected output and the output that the code gives.
4. Fix each problem in `ai_candidate.py` with a small change.
5. Say which tests were missing, and write them.

Talk through your reasoning as you would with an interviewer. Try to read the code before you run the tests. Keep `solution.py`, `solution.md` and `ai_review_answers.md` closed until you finish.

**Commands:** Run these from the top folder of the bank.

Run the candidate against the tests:

```
practicebank test e005 --target candidate
```

Restore the original candidate once the card is committed:

```
git checkout -- coding/e005_timestamped_key_value_store/ai_candidate.py
```
