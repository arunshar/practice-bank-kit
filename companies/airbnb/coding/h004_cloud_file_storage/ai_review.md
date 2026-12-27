# h004 AI review card

**Task:** Build an in-memory file storage in two versions. `FileStorage` supports adding, copying and searching files, user accounts with a capacity, and compression. It also includes Variant 2, where a smaller capacity deletes files. `CloudStorage` supports deletion, a ranking by size, user merges, and backups with restore. The full statement, with the examples and the numbered assumptions, is in [question.md](question.md).

**Situation:** An AI assistant was given that statement and produced `ai_candidate.py`. A teammate wants to merge it. You are the reviewer, and the code is not yet trusted.

**Your job in 30 minutes:**
1. Read `question.md` first, and then read `ai_candidate.py` from top to bottom.
2. Find the problems. Write down what you suspect before you run any test.
3. Prove each problem with a small failing input, the output you get, and the output you expected.
4. Fix each problem in `ai_candidate.py` with the smallest change that is correct.
5. Say which tests were missing, and write them.

Talk while you work, as you would in the real round. Say why each expected output follows from the statement. A green test run is evidence, but it is not a proof that the code is correct.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```
practicebank test h004 --target candidate
```

Restore the original candidate once the card is committed:

```
git checkout -- coding/h004_cloud_file_storage/ai_candidate.py
```

Open `ai_review_answers.md` only after you finish.
