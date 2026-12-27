# n002 AI review card

**Task:** The code must search a directory tree and return the groups of files that hold exactly the same bytes. It also has a threaded version, an exact comparison of a given list of files, an index that follows writes and deletions, and a version that reads a text listing with inline contents. The full statement, with the rules and the assumptions, is in `question.md`. Read its Assumptions section before you start, because it defines the expected behavior.

**Situation:** An AI assistant produced `ai_candidate.py` from that statement. The code looks finished, but nobody has reviewed it. You decide whether it can be merged.

**Your job (30 minutes):**

1. Read the code against the statement and find the problems.
2. Prove each problem with a failing input. Write down the output that you get and the output that you expect.
3. Fix each problem in `ai_candidate.py` with the smallest change that is correct.
4. Say which tests were missing, and write them. The supplied tests may not cover every rule in the statement.

Talk while you work, as you would in the interview. Say what you check and why. Do not open `ai_review_answers.md` or `solution.py` before you finish.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```bash
practicebank test n002 --target candidate
```

Restore the original candidate, once the card is committed:

```bash
git checkout -- coding/n002_duplicate_files/ai_candidate.py
```
