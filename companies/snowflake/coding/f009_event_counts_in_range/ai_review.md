# f009 AI review card

**Task:** Build a counter for a stream of typed events. `EventCounter` records events whose timestamps never go down, and it returns how many events of one type fall inside a time range that includes both ends. A query must not scan every stored event. The code also covers two variants. `OutOfOrderEventCounter` accepts events in any time order, and `RecentKeyWindow` answers questions about the keys in the last few records. Read [question.md](question.md) for the full statement, including the examples and the assumptions.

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
practicebank test f009 --target candidate
```

Restore the original candidate once the card is committed:

```bash
git checkout -- coding/f009_event_counts_in_range/ai_candidate.py
```

The restore command discards your fixes. Copy the file to another place first if you want to keep a copy.
