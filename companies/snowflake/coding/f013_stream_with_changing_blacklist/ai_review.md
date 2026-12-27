# f013 AI review card

**Task:** Integers arrive one at a time while a blacklist changes. The base class sends out each arriving value that is not on the blacklist at that moment, and its filter call flips the status of a value. The code also covers two variants. In the first, a filter edit carries an add or remove flag, and the class reports when the edit changes the visibility of a value that already arrived. In the second, each report also carries a number of copies. Read [question.md](question.md) for the full statement, including the examples, the constraints and the assumptions.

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
practicebank test f013 --target candidate
```

Restore the original candidate once the card is committed:

```bash
git checkout -- coding/f013_stream_with_changing_blacklist/ai_candidate.py
```

The restore command discards your fixes. Copy the file to another place first if you want to keep a copy.
