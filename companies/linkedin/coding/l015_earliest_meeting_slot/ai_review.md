# l015 AI review card

**Task:** A calendar holds meetings in any order, and they may overlap. The code has to find the earliest time, at or after a given time, when a new meeting of a given length fits. It also covers the variants: a limit on when the meeting must end, a fixed calendar that answers many questions, a calendar that takes bookings, a calendar that threads share, and the source's `Scheduler` classes. Read [question.md](question.md) for the full statement, including the examples and the assumptions.

**What you get:** An AI assistant produced `ai_candidate.py` as its answer to this task. Nobody has reviewed it yet.

**Scope:** Review the code from the top of the file through `ThreadSafeCalendar`. The classes below it (`Scheduler`, `ThreadSafeScheduler`, the tree node helpers and `LargeScheduler`) are supporting code with no planted bugs.

**Your job, in 30 minutes:**

1. Read the code and compare it with the rules in `question.md`.
2. Find the problems.
3. Prove each problem with a failing input, and write down the expected output.
4. Fix each problem with a small change.
5. Say which tests were missing.

Talk while you work, as you would in the interview. Do not open `ai_review_answers.md`, `solution.md` or `solution.py` before you finish.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```bash
practicebank test l015 --target candidate
```

Restore the original candidate once the card is committed:

```bash
git checkout -- coding/l015_earliest_meeting_slot/ai_candidate.py
```

The restore command discards your fixes. Copy the file to another place first if you want to keep a copy.
