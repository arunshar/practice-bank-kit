# e001 AI review card

**Task:** Build an in-memory file system with Unix-style commands. It starts with only the root directory `/`. It creates, lists and removes files and directories, and it keeps a current directory, so a path may be absolute or relative. It also reads and writes the text of files, and a small shell class runs the same operations from command lines. The full statement, with the error table and the assumptions, is in [question.md](question.md).

**The code:** An AI assistant produced [ai_candidate.py](ai_candidate.py) from that statement. It has the same classes and methods as the reference solution. Nobody has reviewed it yet.

**Your job (30 minutes):**

1. Read the code against the rules in `question.md`. Do this before you run any test.
2. Find the problems.
3. Prove each problem with a short failing input. Write down the output you get and the output you expect.
4. Fix each problem in `ai_candidate.py` with a small change.
5. Say which tests were missing, and write them.

Talk aloud while you work, as you would with an interviewer. Do not open `ai_review_answers.md` or `solution.py` until you finish.

**Commands:** Run both from the top folder of the bank.

This command runs the candidate against the tests:

```bash
practicebank test e001 --target candidate
```

This command restores the original candidate once the card is committed:

```bash
git checkout -- coding/e001_in_memory_file_system/ai_candidate.py
```

A green test run is not proof that the code is correct, so keep checking the rules after the tests pass.
