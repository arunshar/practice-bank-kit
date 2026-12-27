# f016 AI review card

**Task:** The class `FileSystem` keeps directories and text files in memory. It can list a path, create a directory with its missing parents, append text to a file, and read a file back. Each kind of invalid call has its own error, and a call that fails must leave everything as it was. The class `ExtendedFileSystem` adds `delete`, with a flag for recursive removal, and `mv`, which gives an entry an exact new path. Paths may be many thousands of levels deep, and one file may receive many small appends. Read [question.md](question.md) for the full statement, including the examples, the constraints and the assumptions.

**What you get:** An AI assistant produced `ai_candidate.py` as its answer to this task. Nobody has reviewed it yet.

**Your job, in 30 minutes:**

1. Read the code and compare it with the rules in `question.md`.
2. Find the problems.
3. Prove each problem with a failing input, and write down the expected output.
4. Fix each problem with a small change.
5. Say which tests were missing.

Talk while you work, as you would in the interview. Do not open `ai_review_answers.md`, `solution.md` or `solution.py` before you finish.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```bash
practicebank test f016 --target candidate
```

Restore the original candidate once the card is committed:

```bash
git checkout -- coding/f016_in_memory_file_system/ai_candidate.py
```

The restore command discards your fixes. Copy the file to another place first if you want to keep a copy.
