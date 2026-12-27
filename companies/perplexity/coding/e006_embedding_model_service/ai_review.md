# e006 AI review card

**Task:** Many caller threads each hold a short token sequence, and one embedding model is much cheaper per sequence when it receives several at once. The service accepts sequences from the callers, groups them into shared model calls, and returns one future for each sequence. It must follow every rule in the statement for batching, concurrency, errors, cancellation and shutdown. A separate helper, `plan_batches`, groups a plain list of lengths by the same batch rules. The full statement, with the variants and the assumptions, is in `question.md`.

**What you have:** An AI assistant produced `ai_candidate.py` from that statement. It has the same public names and signatures as the reference solution. Treat it as a pull request that you must review before it ships.

**Your job in 30 minutes:**

1. Read `question.md`, and then read `ai_candidate.py` from top to bottom before you run anything.
2. Find the problems.
3. Prove each problem with a failing input. Write down the expected output and the actual output.
4. Fix each problem in `ai_candidate.py` with the smallest change that is correct.
5. Say which tests were missing, and write them.

Say your reasoning out loud, as you would in the interview. Keep `ai_review_answers.md` closed until you finish.

**Commands:** Run these from the root of the bank.

```text
practicebank test e006 --target candidate
git checkout -- coding/e006_embedding_model_service/ai_candidate.py
```

The first command runs the candidate against the tests. The second command restores the original candidate, and it works once the card is committed.
