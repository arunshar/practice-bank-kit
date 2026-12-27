# s004 AI review card

**Task:** Given a string, find the longest contiguous piece in which no character repeats. The code returns its length and also the piece itself, and the earliest piece wins a tie. The module also covers a first version that takes about 2N steps, a variant that allows up to `limit` copies of each character, a stream that receives one character at a time, and a text that is split into blocks. Read [question.md](question.md) for the full statement, the follow-ups and the assumptions.

**Where the code came from:** An AI assistant produced [ai_candidate.py](ai_candidate.py) from that prompt. It reads well, but nobody has reviewed it yet.

**Your job in 30 minutes:**

1. Read the code before you run anything, and say aloud what each function promises.
2. Find the problems. Compare the code with the statement, the assumptions and its own docstrings.
3. Prove each problem with a failing input, the expected output and what the code does.
4. Fix each problem in `ai_candidate.py` with the smallest change that is correct.
5. Say which tests were missing or too weak, and write at least one new test.

**Commands:** Run these from the root of the bank.

```bash
# run the candidate against the tests
practicebank test s004 --target candidate

# restore the original candidate, once the card is committed
git checkout -- coding/s004_longest_unique_substring/ai_candidate.py
```

**Rules:** Do not open `solution.py`, `solution.md` or `ai_review_answers.md` until you finish. Passing tests do not prove that the code is right, so keep reading after the tests turn green.
