# u131 AI review card

**Task:** The program works out the order in which services must be built. `build_order` takes the number of services, a list of pairs and one target. The pair `(a, b)` says that service `a` depends on service `b`. The result holds the target and every service that it needs, with every need first. The file also holds the variants: an empty result for a cycle, an order for all services, a planner for many targets, and the rounds of a parallel build. Read `question.md` for the full statement. Its "Assumptions" section settles the points that the question leaves open, and it is the contract for this review.

**Situation:** An AI assistant produced `ai_candidate.py` from that statement. The code is not ready to merge, and you are the reviewer.

**Your job in 30 minutes:**

1. Read the code before you run anything, and compare it with the contract.
2. Find the problems.
3. Prove each problem with a small failing input, the output that the code gives, and the output that the contract expects.
4. Fix each problem in `ai_candidate.py` with the smallest change that works.
5. Say which single test points most directly at each problem.

Speak your reasoning aloud as you would in the interview. Treat a passing test suite as evidence only for the cases that it covers.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```bash
practicebank test u131 --target candidate
```

Restore the original candidate, once the card is committed:

```bash
git checkout -- coding/u131_service_build_order/ai_candidate.py
```

Do not open `ai_review_answers.md`, `solution.py` or `solution.md` before you finish.
