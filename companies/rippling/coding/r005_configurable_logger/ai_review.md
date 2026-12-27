# r005 AI review card

**Task:** Build a logger that is set up with a list of handlers. The handlers remove a string, truncate, convert to upper case, or store the message without printing it. The basic logger passes each handler's output to the next one, and a variant gives every handler the original message. Stored messages can be searched by keywords, either by whole word or by substring. The module also builds handlers from configuration. Read `question.md` for the full statement, the assumptions and the variants.

**Situation:** An AI assistant wrote `ai_candidate.py` as its answer to this task. The code is complete and has the same public interface as the bank's solution. You are the reviewer who decides whether it can ship.

**Your job in 30 minutes:**

1. Read the code against the statement and its assumptions.
2. Find the problems.
3. Prove each problem with a failing input, the output you get, and the output you expect.
4. Fix each problem with a small change.
5. Say which tests were missing, and write them.

Talk while you work, as you would in the interview. Explain why each fix is correct. Do not assume that a passing test suite means that the code is right.

**Commands:** Run these from the root of the bank.

```
practicebank test r005 --target candidate
git checkout -- coding/r005_configurable_logger/ai_candidate.py
```

The first command runs the candidate against the tests. The second command restores the original candidate once this card is committed, and it discards your edits.

Keep `ai_review_answers.md` closed until you finish.
