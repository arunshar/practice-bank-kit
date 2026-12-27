# g007 AI review card

**Task:** Merge tree `t2` into tree `t1` and return a new tree. The two roots always merge. A merged pair takes its name from the `t1` node and its value from the `t2` node. Each `t1` child pairs with the leftmost unmatched `t2` sibling of the same name, and a pair merges recursively. An unmatched `t1` child keeps its place with its whole subtree, and every unmatched `t2` child goes at the end in its original order. The inputs must not change, and a tree can be 100,000 levels deep. The file `question.md` has the full statement, the examples, the four variants (unique names, per-name rules with `replace`, merging k trees, and an in-place merge) and the assumptions.

**Setup:** An AI coding assistant was given this problem and produced `ai_candidate.py`. The file implements the same public API as the reference: `Node`, `from_dict`, `to_dict`, `to_json`, `copy_tree`, `merge_trees`, `merge_json`, `merge_trees_unique`, `merge_with_rules`, `merge_many` and `merge_in_place`. The code looks clean and the docstrings sound confident. Treat it the way you would treat a pull request from a teammate who used an assistant.

**Your job in 30 minutes:**

1. Read `ai_candidate.py` against the statement in `question.md`.
2. Find every place where the code does not do what the statement asks.
3. Prove each problem with a small failing input, the output the code gives, and the output it should give.
4. Fix each problem with the smallest change that keeps the stated complexity of O(n1 + n2).
5. Say which tests were missing, and write a new test for any problem that the existing tests do not catch.

Talk through your reasoning out loud, as you would in the interview. Do not open `solution.py`, `solution.md` or `ai_review_answers.md` until you are done.

**Commands:** Run these from the root of the bank.

```bash
practicebank test g007 --target candidate                                                  # run ai_candidate.py against test_solution.py
practicebank test g007 --target candidate                        # the same run with full unittest output
git checkout -- coding/g007_merge_named_tree_nodes/ai_candidate.py  # restore the original candidate
```
