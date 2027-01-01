# u117 AI review card

**Task:** Given two nodes of a tree, return the lowest node that has both of them in its subtree, where a node counts as part of its own subtree. The same file answers this for a plain binary tree, a search tree, a tree with any number of children, and nodes that only know their parent. Some functions must also handle a target that is not in the tree. Read `question.md` for the full statement, the examples and the assumptions.

**Setup:** An AI assistant produced `ai_candidate.py` from that statement. It has the same classes and the same six public functions as the reference solution. Treat it as a pull request from a teammate that you must approve or reject.

**Your job:** You have 30 minutes. Do these steps in order, and speak your reasoning aloud.

1. Read the code before you run anything, and say what each function promises.
2. Find the problems. Check the results, the edge cases, the rules in the assumptions and the running times.
3. Prove each problem with a failing input. Give the expected output and the output that the code produces.
4. Fix each problem in `ai_candidate.py` with the smallest change that is correct.
5. Say which tests catch each problem, and whether a test is missing.

Do not open `solution.py`, `solution.md` or `ai_review_answers.md` until you finish.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```
practicebank test u117 --target candidate
```

Restore the original candidate after you edit it. This works once the card is committed:

```
git checkout -- coding/u117_lowest_common_ancestor/ai_candidate.py
```
