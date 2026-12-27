# l017 AI review card

**Task:** You get a list of integers, and the code has to return the largest sum of a nonempty block of neighboring entries. It also covers three variants. The first returns the block's position under a fixed tie rule, the second treats the list as a circle, and the third is a class that answers range questions while the numbers change. Read [question.md](question.md) for the full statement, including the examples and the assumptions.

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
practicebank test l017 --target candidate
```

Restore the original candidate once the card is committed:

```bash
git checkout -- coding/l017_maximum_subarray_sum/ai_candidate.py
```

The restore command discards your fixes. Copy the file to another place first if you want to keep a copy.
