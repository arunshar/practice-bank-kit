# s047 AI review card

**Task:** The code finds the lowest common ancestor of two nodes, which is the deepest node whose subtree contains both of them. The base function works on a binary search tree with unique values. A second function handles any binary tree, and each of these two has a second form for trees of at most 500 levels. Three more functions handle values that may be absent, a list of targets, and a search tree with repeated values. The full statement is in `question.md`, and its Assumptions section is part of the contract.

**Situation:** An AI assistant produced `ai_candidate.py` from that statement. A teammate wants to merge it, and you are the reviewer.

**Your job in 30 minutes:**

1. Read the code against `question.md` and against the promises in its own docstrings.
2. Find the problems.
3. Prove each one with a failing input, the output that you get and the expected output.
4. Fix each one with the smallest change that meets the contract.
5. Say which tests were missing from `test_solution.py`, and write them.

**Commands:** Run these from the root of the bank.

```bash
practicebank test s047 --target candidate
git checkout -- coding/s047_lowest_common_ancestor/ai_candidate.py
```

The first command runs the candidate against the tests. The second command restores the original candidate, and it works once the card is committed. It discards your edits, so copy the file to another place first if you want to keep them.

**Rules:** Edit only `ai_candidate.py`, and put any new tests in a scratch file. Do not open `solution.py`, `solution.md` or `ai_review_answers.md` until you finish. Talk aloud as you work, because the interviewer grades how you check the code as well as what you find.
