# f002 AI review card

**Task:** Plan a set of courses that have prerequisites. The base functions tell whether every course can be finished, give a valid order, and show one cycle when no order exists. The timed functions return the total time under four rules: unit durations, batches that wait for each other, a start after any one prerequisite, and a start after all prerequisites with no batches. A last function runs course objects that can fail and need another attempt. Read [question.md](question.md) for the full statement, including the pair directions, the numbering and the assumptions.

**What you get:** An AI assistant produced `ai_candidate.py` as its answer to this task. Nobody has reviewed it yet.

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
practicebank test f002 --target candidate
```

Restore the original candidate once the card is committed:

```bash
git checkout -- coding/f002_course_plan_with_batches/ai_candidate.py
```

The restore command discards your fixes. Copy the file to another place first if you want to keep a copy.
