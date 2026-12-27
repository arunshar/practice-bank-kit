# a016 AI review card

**Task:** Two branches are strings, and each character is the priority of one commit. A letter that comes earlier in the alphabet has a higher priority. You merge the branches into one string and keep the order inside each branch. A conflict is a pair of positions where the earlier character is greater than the later one. The code must return the fewest conflicts that any valid merge can have. The same module also counts the conflicts in a finished string and answers three variants: cross-branch conflicts only, the best merge itself, and branches given as runs. The full statement and the agreed rules are in `question.md`. Read its Constraints, Variants and Assumptions sections before you start.

**The code:** An AI assistant produced `ai_candidate.py` from that statement. Nobody has reviewed it yet. Treat it as a pull request that you must approve or fix.

**Your job in 30 minutes:**

1. Read `ai_candidate.py` from top to bottom before you run anything. Say what each function promises.
2. Find the problems. Check the code against the rules in `question.md`, and do not stop when the tests are green.
3. Prove each problem with a failing input. Write down the output you get and the output you expect.
4. Fix each problem with the smallest change that you can defend.
5. Say which tests were missing from the suite, and write them.

**Commands:** Run these from the root of the bank.

```bash
practicebank test a016 --target candidate
git checkout -- coding/a016_commit_branch_merge_conflicts/ai_candidate.py
```

The first command runs the candidate against the existing tests. The second command restores the original candidate once the card is committed, and it discards your edits.

**When you finish:** Compare your notes with `ai_review_answers.md`. Do not open that file earlier.
