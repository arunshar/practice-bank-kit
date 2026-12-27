# k004 AI review card

**Task:** The code is an in-memory cloud storage. It keeps the size and the owner of each file, and it gives each user a limit on the total size. A user can upload, compress and decompress files. A lower limit may force the storage to delete some of the user's files in a fixed order. A second class adds an administrator without a limit, file copies and a search by prefix and suffix. The full statement, the examples, the constraints and the numbered assumptions are in `question.md`. Treat all of them as part of the specification.

**Situation:** An AI assistant produced `ai_candidate.py` from that statement. It has the same public API as the reference solution. The author wants to merge it, and you are the reviewer.

**Your job in 30 minutes:**
1. Read the code before you run anything, and say what each part is meant to do.
2. Find the problems.
3. Prove each problem with a failing input, the output that the code gives and the output that the specification requires.
4. Fix each problem with the smallest change that is correct.
5. Say which tests were missing, and write them.

**Commands:** Run these from the root of the bank.

```bash
# run the candidate against the tests
practicebank test k004 --target candidate

# restore the original candidate, once the card is committed
git checkout -- coding/k004_cloud_storage_capacity/ai_candidate.py
```

**Rules:** Do not open `ai_review_answers.md`, `solution.py` or `solution.md` before you finish. Explain your reasoning aloud, as you would to an interviewer.
