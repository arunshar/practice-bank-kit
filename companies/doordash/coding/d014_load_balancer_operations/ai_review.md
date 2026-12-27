# d014 AI review card

**Task:** A load balancer starts empty and processes a script of `ADD`, `REMOVE`, `RR` and `GET` commands. `RR` picks a server by round robin, and `GET` picks the owner of a key on a hash ring. The public API also has one class for each routing rule, and a `ProductionBalancer` for the first follow-up. The contract covers ties, an empty pool, a server that returns, and the inputs that must raise `ValueError`. Read `question.md` for the full statement, the follow-ups and the assumptions.

**Setup:** An AI assistant produced `ai_candidate.py` from that prompt. It has the same public API as the reference. Treat it as a pull request that you must approve or reject.

**Your job in 30 minutes:**

1. Read the code against the contract in `question.md` before you run anything.
2. Find the problems.
3. Prove each problem with a failing input, the output you got, and the expected output.
4. Fix each problem in `ai_candidate.py` with the smallest change that is correct.
5. Say which tests were missing, and write them.

Talk aloud as you work. The interviewer wants to hear how you decide what to trust and what to check. Do not open `ai_review_answers.md`, `solution.py` or `solution.md` until you finish.

**Commands:** Run these from the root of the bank.

```text
practicebank test d014 --target candidate
git checkout -- coding/d014_load_balancer_operations/ai_candidate.py
```

The first command runs the candidate against the tests. The second command restores the original candidate once the card is committed, and it discards your edits.
