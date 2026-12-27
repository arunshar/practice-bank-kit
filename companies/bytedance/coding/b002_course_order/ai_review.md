# b002 AI review card

**Setup:** An AI assistant was given the b002 prompt and produced `ai_candidate.py`. The code reads well, and the assistant said that it was finished. You are the engineer who decides whether it can be merged.

**Task that the assistant was given:** The code plans courses that have prerequisites. It must say whether all the courses can be completed, and it must return a valid order. It must also cover these variants:

- an order from depth-first search, and the courses of one cycle
- an order from the graph with its arrows reversed
- the lexicographically smallest order
- a cycle check on a graph that arrives as text
- a shortest word ladder

Read `question.md` for the full statement, the input limits and the assumptions. The course form uses pairs `[a, b]` where `b` comes first. The smallest-order variant uses edges `[u, v]` where `u` comes first.

**Your job (30 minutes):**

1. Read `ai_candidate.py` and explain what each part does.
2. Find the problems. Compare every function with the statement, the limits and the assumptions in `question.md`.
3. Prove each problem with a concrete input. State the behavior that you expected and the behavior that you got.
4. Fix each problem with the smallest change that you can defend.
5. Say which tests were missing, and write at least one of them.

**Suggested timing:** Read for 10 minutes before you run anything. Spend 15 minutes on proofs and fixes, and keep 5 minutes for the missing tests and a short summary. Talk aloud the whole time, because the interviewer grades your reasoning as well as the final code.

**Commands:** Run these from the root of the bank.

```
practicebank test b002 --target candidate
git checkout -- coding/b002_course_order/ai_candidate.py
```

The first command runs the candidate against the tests. The second command restores the original candidate, and it works once the card is committed.

**Rules:** Do not open `solution.py`, `solution.md` or `ai_review_answers.md` before you finish. A green test run does not prove that the code is correct, so keep reading after the tests pass.
