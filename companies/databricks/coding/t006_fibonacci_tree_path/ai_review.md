# t006 AI review card

**Task:** A Fibonacci tree of order k has a left subtree of order k-1 and a right subtree of order k-2. Order 1 is a single node and order 0 is empty. Given k and two node labels, the code must return the path between the two nodes without building the tree. The module also covers the variants: moves in place of labels, three other ways to number the nodes, and a tree with more children per node. The full statement, the examples and the assumptions are in [question.md](question.md).

**The code:** An AI assistant produced `ai_candidate.py` from that prompt. It has the same public functions as the reference solution. Treat it as a pull request from a colleague whom you do not know.

**Your job in 30 minutes:**

1. Read `ai_candidate.py` and explain to yourself how each function works.
2. Find the problems.
3. Prove each problem with a failing input, the output that you get and the output that question.md requires.
4. Fix each problem with the smallest change that you can defend.
5. Say which tests were missing, and write them.

Talk out loud while you work, as you would in the interview. Open `ai_review_answers.md` only when you have finished.

**Commands:** Run these from the root of the bank.

```bash
practicebank test t006 --target candidate
```

This command runs the candidate against the tests in `test_solution.py`.

```bash
git checkout -- coding/t006_fibonacci_tree_path/ai_candidate.py
```

This command restores the original candidate, so that you can practice again. It works once the card is committed.
