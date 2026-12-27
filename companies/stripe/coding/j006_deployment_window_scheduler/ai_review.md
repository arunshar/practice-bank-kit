# j006 AI review card

**Task:** A team may deploy only at certain minutes of a week that repeats. Part 1 takes `allowed` and `freeze` rows and returns the continuous deployable intervals. Part 2 adds a time zone offset to each row, a lead time, a minimum length and a limit `k`, and returns the first `k` deployment windows in UTC. The module also holds the variants and the three interval helpers. The full statement is in [question.md](question.md), and its Constraints, Variants and Assumptions sections are the specification. For $n$ calendar rows, Part 1 should run in $O(n \log n)$ time. Part 2 should add only the cost of the windows it returns when `search_weeks` is 1.

**Setting:** An AI assistant produced [ai_candidate.py](ai_candidate.py) from that statement. You are the engineer who decides whether it can be merged. The code reads well, but nobody has checked it.

**Your job in 30 minutes:**

1. Read the code before you run anything, and write down what you suspect.
2. Find the problems.
3. Prove each problem with a failing input, the output you got and the output you expected.
4. Fix each problem with the smallest change that is correct.
5. Say which tests were missing, and write at least one of them.

**Commands:** Run these from the root of the bank.

```text
practicebank test j006 --target candidate
git checkout -- coding/j006_deployment_window_scheduler/ai_candidate.py
```

The first command runs the candidate against the tests. The second command restores the original candidate once the card is committed, so you can practice again.

**Rules:** Do not open `solution.py`, `solution.md` or `ai_review_answers.md` before the 30 minutes are over. Explain your reasoning aloud, because the interviewer grades how you check the code as well as what you find.
