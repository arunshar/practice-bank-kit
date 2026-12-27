# u014 AI review card

**Task:** Turn a square grid whose side is a power of 2 into a quad tree. A region with one shared value becomes a leaf, and any other region becomes an internal node with four children. The file has one function for binary grids, one for grids of any integers, and one that rebuilds the grid from a tree. The full statement, with its examples, variants, follow-ups and assumptions, is in [question.md](question.md).

**Setting:** An AI assistant produced `ai_candidate.py` as its answer to that statement. It uses the same function and class names as the exercise. Treat it as a pull request from a colleague who sounds confident.

**Your job in 30 minutes:**

1. Read the whole file before you run anything, and say aloud what each part promises.
2. Find the problems. Check every function against the statement, including its variants, follow-ups and assumptions, and check that the claimed costs are true.
3. Prove each problem with a small failing input. Write down the output you get and the output you expect.
4. Fix each problem with the smallest change that is correct, and run the tests again.
5. Say which tests were missing, and write them.

**Commands:** Run these from the root of the bank.

```bash
practicebank test u014 --target candidate
git checkout -- coding/u014_quad_tree_from_grid/ai_candidate.py
```

The first command runs the candidate against the tests. The second command restores the original candidate once the card is committed.

**Before you look at the answers:** A green test run does not prove that the code is right, and unusual code is not always wrong. Decide for yourself when the review is done, and then open `ai_review_answers.md`.
