# b014 AI review card

**Time:** 30 minutes.

**The task:** You get a binary tree whose nodes hold integers, and the integers can be negative. The code must find the path with the largest sum and also return the values on that path from left to right. A path follows parent-child links, visits no node twice, and holds at least one node. The same module also answers the variants: the best root-to-leaf path, a check for a downward path with a given sum, and the best path under an extra rule (no root, no leaves, or leaf to leaf). The full statement, with the tie rules and the edge cases, is in `question.md`.

**The situation:** An AI assistant produced `ai_candidate.py` from that statement. It looks finished, and you are the reviewer who decides whether it can be merged.

**Your job:**

1. Read `question.md` and then `ai_candidate.py`. Write down what you suspect before you run anything.
2. Find the problems.
3. Prove each one with a failing input, the output that the code gives, and the output that you expect.
4. Fix each one with the smallest change that you can defend.
5. Say which tests were missing, and write at least one of them.

Talk while you work, as you would in the real round. Say which rule from the statement you are checking and why you believe a line is right or wrong.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```bash
practicebank test b014 --target candidate
```

Restore the original candidate after your attempt. This works once the card is committed:

```bash
git checkout -- coding/b014_tree_max_path/ai_candidate.py
```

A passing test run does not prove that the code is right, so keep comparing the code with the statement. Do not open `ai_review_answers.md`, `solution.py` or `solution.md` until your time is up.
