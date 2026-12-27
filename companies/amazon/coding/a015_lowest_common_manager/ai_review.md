# a015 AI review card

**Task:** A company hierarchy has one person at the top, and everyone else has one direct manager. Given two employees, the code must return the lowest person whose organization contains both of them. A person belongs to their own organization. The same module also answers the variants: a map from managers to their reports, a plain binary tree, and a whole list of employees for both input formats. The full statement and the agreed rules are in `question.md`. Read its Assumptions section before you start, because it settles the edge cases.

**The code:** An AI assistant produced `ai_candidate.py` from that statement. It reads well, and nobody has reviewed it yet. Treat it as a pull request that you must approve or fix.

**Your job in 30 minutes:**

1. Read `ai_candidate.py` from top to bottom before you run anything. Say what each function promises.
2. Find the problems. Check the code against the rules in `question.md`, and do not stop when the tests are green.
3. Prove each problem with a small failing input. Write down the output you get and the output you expect.
4. Fix each problem with the smallest change that you can defend.
5. Say which tests were missing from the suite, and write them.

**Commands:** Run these from the root of the bank.

```bash
practicebank test a015 --target candidate
git checkout -- coding/a015_lowest_common_manager/ai_candidate.py
```

The first command runs the candidate against the existing tests. The second command restores the original candidate once the card is committed, and it discards your edits.

**When you finish:** Compare your notes with `ai_review_answers.md`. Do not open that file earlier.
