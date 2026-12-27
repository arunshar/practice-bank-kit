# f006 AI review card

**Task:** Build an in-memory key-value store in which changes can be grouped into transactions, and a transaction can be opened inside another one. A commit hands the changes to the parent transaction, or makes them permanent when there is no parent. A rollback drops them. The code also covers three follow-ups: a store whose reads do not slow down with nesting depth, a store that many threads share, and a store that keeps large values on disk. Read [question.md](question.md) for the full statement, including the examples and the assumptions.

**What you get:** An AI assistant produced `ai_candidate.py` as its answer to this task. Nobody has reviewed it yet.

**Your job, in 30 minutes:**

1. Read the code and compare it with the rules in `question.md`.
2. Find the problems.
3. Prove each problem with a failing input, and write down the expected output.
4. Fix each problem with a small change.
5. Say which tests were missing.

Talk while you work, as you would in the interview. Do not open `ai_review_answers.md` or `solution.py` before you finish.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```bash
practicebank test f006 --target candidate
```

Restore the original candidate once the card is committed:

```bash
git checkout -- coding/f006_nested_transaction_store/ai_candidate.py
```

The restore command discards your fixes. Copy the file to another place first if you want to keep a copy.
