# g001 AI review card

**Task:** The module solves the interval scheduling family around Meeting Rooms II. Every interval is half-open, so a meeting that ends at t and one that starts at t never conflict. The base function returns the fewest rooms that let every meeting run. The other functions cover the follow-ups and variants: room assignment, sharded input, cyclic days, daily jobs, on-call consolidation, the gate, common free time, car rentals with a fleet cap, exact concurrency, weighted job scheduling, a CPU pool and Meeting Rooms III. The full statement, the examples, the constraints and the assumptions are in `question.md`.

**Setup:** An AI coding assistant was asked to implement this module, and it produced `ai_candidate.py`. The file has the same public API that `test_solution.py` imports. Treat it as a pull request from a teammate who used the assistant, and review it before it merges.

**Your job in 30 minutes:**

1. Read `ai_candidate.py` against `question.md`, and pay attention to the stated rules and constraints.
2. Find the problems. A problem can be a wrong answer, a broken rule from the statement or a complexity that does not meet the stated limits.
3. Prove each problem with a small failing input, the output the code gives and the output it should give.
4. Fix each problem with the smallest change that makes it correct.
5. Say which tests were missing, and write a test for any problem that the current suite does not catch.

Think aloud as you go, the way you would with an interviewer watching. When you think the code is clean, say so and explain why.

**Commands:** Run these from the root of the bank.

```bash
practicebank test g001 --target candidate     # runs ai_candidate.py against test_solution.py
git checkout -- coding/g001_meeting_rooms_interval_family/ai_candidate.py   # restores the original candidate
```

Do not open `ai_review_answers.md` until you are done.
