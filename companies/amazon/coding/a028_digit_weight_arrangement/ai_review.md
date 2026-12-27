# a028 AI review card

**Task:** You get package weights from 0 to 9, and you must use every package once. The code must put them in an order where every two neighbors sum to at most 9, or report that no such order exists. The same module also answers the variants and follow-ups: a yes or no check, a digit string version, a version for any integers with any limit, and a simpler version that sorts. The full statement and the agreed rules are in `question.md`. Read its Follow-ups and Assumptions sections before you start, because they settle the edge cases.

**The code:** An AI assistant produced `ai_candidate.py` from that statement. It reads well, and nobody has reviewed it yet. Treat it as a pull request that you must approve or fix.

**Your job in 30 minutes:**

1. Read `ai_candidate.py` from top to bottom before you run anything. Say what each function promises.
2. Find the problems. Check the code against the rules in `question.md`, and do not stop when the tests are green.
3. Prove each problem with a small failing input. Write down the output you get and the output you expect.
4. Fix each problem with the smallest change that you can defend.
5. Say which tests were missing from the suite, and write them.

**Commands:** Run these from the root of the bank.

```bash
practicebank test a028 --target candidate
git checkout -- coding/a028_digit_weight_arrangement/ai_candidate.py
```

The first command runs the candidate against the existing tests. The second command restores the original candidate once the card is committed, and it discards your edits.

**When you finish:** Compare your notes with `ai_review_answers.md`. Do not open that file earlier.
