# l001 AI review card

**Task:** A phone keypad prints letters on its digit keys. The code has to list every letter string that a number can spell, and it has to find the known words that spell a whole number. It also covers the variants: a JSON request, an index for many lookups, suggestions while the user types, and a word list that threads share. Read [question.md](question.md) for the full statement, including the examples and the assumptions.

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
practicebank test l001 --target candidate
```

Restore the original candidate once the card is committed:

```bash
git checkout -- coding/l001_phone_keypad/ai_candidate.py
```

The restore command discards your fixes. Copy the file to another place first if you want to keep a copy.
