# c013 AI review card

**Task:** Build an in-memory file system that keeps one physical copy of each distinct content. Many paths may hold equal contents, and they all read from the same copy. A size index and a supplied hash function help to find equal contents. The hash function may return the same value for different contents. Read `question.md` for the full statement, the follow-ups and the assumptions.

| Class | What it must do |
|---|---|
| `FileSystem` | Files are written once. It has `writefile`, `readfile`, `original_path` and `stored_copies`. |
| `HashSavingFileSystem` | It has the same methods and results, and it follows the rules about hash calls in `question.md`. |
| `DeletableFileSystem` | Files can be deleted and overwritten. It adds `deletefile` and `paths_sharing`, and it has no `original_path`. |

**Where the code came from:** An AI assistant produced `ai_candidate.py` from the prompt. Nobody has reviewed it yet. Treat its docstrings as claims that you must check.

**Your job in 30 minutes:**

1. Read `ai_candidate.py` and say in one or two sentences how each class works.
2. Find the problems. Check the code against every rule in the Assumptions section of `question.md`.
3. Prove each problem with a failing input, the output you get and the output you expect.
4. Fix each problem in `ai_candidate.py` with the smallest clear change.
5. Say which tests were missing, and write at least one of them.

Try to read the code before you run the tests. Do not open `solution.py`, `solution.md` or `ai_review_answers.md` until you finish.

**Commands:** Run these from the root of the bank.

```bash
# Run the candidate against the tests.
practicebank test c013 --target candidate

# Restore the original candidate. This works once the card is committed.
git checkout -- coding/c013_dedup_file_system/ai_candidate.py
```
