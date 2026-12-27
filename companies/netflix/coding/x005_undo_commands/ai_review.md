# x005 AI review card

**The task:** Build a system that records commands with tags and can undo them. A plain undo takes back the newest active command. An undo with a tag takes back the newest active command that carries this tag, and it leaves newer commands alone. The module also covers the variants: an error mode for the empty case, `undo_any`, a limited history, redo, and commands that run real functions. The full statement, with all assumptions, is in [question.md](question.md).

**The code:** An AI assistant produced `ai_candidate.py` from that statement. It has the same classes and methods as the reference API. Treat it as a pull request from a colleague, and decide whether it can be merged.

**Your job in 30 minutes:**

1. Read `question.md`, and then read the code before you run anything.
2. Find the problems.
3. Prove each problem with a small failing input, and state the output you expect and the output you get.
4. Fix each problem in `ai_candidate.py`, and keep the change small.
5. Say which tests were missing, and write them.

Explain your reasoning out loud, as you would in the interview. Do not open `solution.py`, `solution.md` or `ai_review_answers.md` before you finish.

**Commands:** Run them from the root of the bank.

Run the candidate against the tests:

```
practicebank test x005 --target candidate
```

Restore the original candidate, once the card is committed:

```
git checkout -- coding/x005_undo_commands/ai_candidate.py
```
