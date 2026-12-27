# a020 AI review card

**Task:** The program reads raw log lines and turns them into sorted reports. Each valid line holds a timestamp, an event id, a user, a category and an amount. The main report adds up events and amounts for each user in each category, and it keeps the best `k` users of every category. The file also holds the variants and follow-ups: a report per user, a ranking by activity, a report with corrections, a report over a time range, a live report, a report with limited memory for repeats, and a data quality count. It also holds a latest-timestamp filter, action counts per user, a ranked group summary, a version history with rollback, a timestamp converter, and count tables that are split over machines and merged. Read `question.md` for the full statement. Its "Assumptions" section settles the points that the question leaves open, and it is the contract for this review.

**Situation:** An AI assistant produced `ai_candidate.py` from that statement. The code is not ready to merge, and you are the reviewer.

**Your job in 30 minutes:**

1. Read the code before you run anything, and compare it with the contract.
2. Find the problems.
3. Prove each problem with a small failing input, the output that the code gives, and the output that the contract expects.
4. Fix each problem in `ai_candidate.py` with the smallest change that works.
5. Say which tests were missing, and write at least one of them.

Speak your reasoning aloud as you would in the interview. Treat a passing test suite as evidence only for the cases that it covers.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```bash
practicebank test a020 --target candidate
```

Restore the original candidate, once the card is committed:

```bash
git checkout -- coding/a020_log_group_report/ai_candidate.py
```

Do not open `ai_review_answers.md`, `solution.py` or `solution.md` before you finish.
