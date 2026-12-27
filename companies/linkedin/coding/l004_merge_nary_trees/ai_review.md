# l004 AI review card

**Task:** Merge two rooted trees whose nodes carry string keys and optional values. Nodes meet only when their keys match and their parents were combined, and a conflict rule picks the value when both nodes hold one. The module also covers a text record format, a serializer, a shared tree for concurrent writers and a binary tree variant. Read `question.md` for the full statement, the constraints and the assumptions.

**Situation:** An AI assistant produced `ai_candidate.py` from that statement. The code has the same public API as the reference solution. Treat it as a pull request that you must approve or fix.

**Your job in 30 minutes:**

1. Read the code and compare it with the statement, including the constraints and assumptions.
2. Find the problems.
3. Prove each problem with a failing input and the expected output.
4. Fix each problem in `ai_candidate.py`.
5. Say which tests were missing from the suite.

Talk while you work, as you would in the interview. Do not open `solution.py`, `solution.md` or `ai_review_answers.md` before you finish.

**Commands:** Run these from the root of the bank.

```bash
# run the candidate against the tests
practicebank test l004 --target candidate

# restore the original candidate after your attempt (works once the card is committed)
git checkout -- coding/l004_merge_nary_trees/ai_candidate.py
```

A green test run does not prove that the code is correct. Check the claims in the docstrings too.
