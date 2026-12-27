# x007 AI review card

**Task:** Given a sequence of show names, show ids or characters, find the longest contiguous block in which no item appears twice. The code must return the length, return the block itself, and answer the two-line program input. It also covers a second version of the block function, small ids, at most `k` copies, and a stream that receives items in batches. The full statement, with the examples and the numbered assumptions, is in `question.md`.

**What you have:** An AI assistant wrote `ai_candidate.py` as its answer to this question. The code looks finished, but nobody has reviewed it.

**Your job in 30 minutes:**

1. Read `ai_candidate.py` against `question.md`.
2. Find the problems.
3. Prove each one with a failing input, the output that the code gives, and the output that you expect.
4. Fix each one in `ai_candidate.py` with the smallest clear change.
5. Say which tests were missing, and write them.

Talk while you work, as you would in the interview. Say what you checked and found correct, too. Do not open `solution.py`, `solution.md` or `ai_review_answers.md` before you finish.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```
practicebank test x007 --target candidate
```

Restore the original candidate once the card is committed:

```
git checkout -- coding/x007_longest_unique_run/ai_candidate.py
```
