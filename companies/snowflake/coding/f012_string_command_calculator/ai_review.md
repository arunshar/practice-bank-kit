# f012 AI review card

**Task:** Build a calculator that reads text commands such as `ADD 2` and `DIV 4` and keeps an exact running total. The flat version applies commands strictly from left to right. A second function gives `MULT` and `DIV` a higher precedence. The `Calculator` class adds bracketed operands, named functions, functions that call other functions, and definitions inside definitions. It must stay fast when calls are nested deeply. Read [question.md](question.md) for the full statement, including the variants and the assumptions.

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
practicebank test f012 --target candidate
```

Restore the original candidate once the card is committed:

```bash
git checkout -- coding/f012_string_command_calculator/ai_candidate.py
```

The restore command discards your fixes. Copy the file to another place first if you want to keep a copy.
