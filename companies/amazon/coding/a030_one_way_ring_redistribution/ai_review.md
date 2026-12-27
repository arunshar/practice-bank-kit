# a030 AI review card

**Task:** Warehouses sit on a ring, and each one holds some products. Moving one product across one edge costs 1, and all moves follow one direction that you choose once. The program finds the smallest total cost that makes all the counts equal. The file also holds five variants: a given direction, the number of products that cross each edge, edges with different costs, moves that may go either way, and warehouses on a line. Read `question.md` for the full statement. Its "Constraints" and "Assumptions" sections are part of the contract for this review.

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
practicebank test a030 --target candidate
```

Restore the original candidate, once the card is committed:

```bash
git checkout -- coding/a030_one_way_ring_redistribution/ai_candidate.py
```

Do not open `ai_review_answers.md`, `solution.py` or `solution.md` before you finish.
