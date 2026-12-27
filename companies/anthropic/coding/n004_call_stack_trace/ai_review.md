# n004 AI review card

**Task:** The code turns program traces into call stacks, and it turns sampled stacks into events. One part reads `enter X` and `exit X` lines, and a timed form of the log also gives durations and exclusive times. Another part reads stacks sampled at fixed intervals. It reports when each frame starts and ends, with an optional rule that a frame must last for `n` samples. The rest covers the follow-ups on leaf grouping, partly visible stacks, collapsed runs and a limited window. The full statement, with the examples and the assumptions, is in [question.md](question.md).

**The code:** An AI assistant produced `ai_candidate.py` as its answer to that statement. It looks finished, but nobody has reviewed it. Treat question.md as the authority when the code and the statement disagree.

**Your job in 30 minutes:**

1. Read `ai_candidate.py` and compare it with the rules in question.md. Read it before you run the tests.
2. Find the problems.
3. Prove each problem with a small failing input. Write down the output that you get and the output that you expect.
4. Fix each problem in `ai_candidate.py` with the smallest change that is correct.
5. Say which tests were missing, and write them. A green test run does not show that the code is correct.

Talk while you work, as you would with an interviewer. Say which rule you are checking and why an input is a good probe.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```
practicebank test n004 --target candidate
```

Restore the original candidate, once the card is committed:

```
git checkout -- coding/n004_call_stack_trace/ai_candidate.py
```

Open `ai_review_answers.md` only after you finish.
