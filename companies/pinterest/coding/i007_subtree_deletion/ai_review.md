# i007 AI review card

**Task:** A forest is stored as one array, where each entry holds the index of that node's parent and a root holds its own index. The code must delete a target node with everything below it, and then move the survivors to the front so that every link still names the right node. It must also cover the variants: survivors only, many targets, parents stored first, a payload array, and compaction in place. The full statement, constraints and assumptions are in [question.md](question.md).

**What you have:** An AI assistant produced `ai_candidate.py` as its answer to this prompt. It has the same public functions as the reference solution. The docstrings in the file state what each function promises, so hold the code to them as well as to question.md.

**Your job (30 minutes):**

1. Read `ai_candidate.py` from top to bottom before you run anything.
2. Find the problems. Compare every function with question.md and with its own docstring.
3. Prove each problem with a small failing input, the output you get and the output you expect.
4. Fix each problem in `ai_candidate.py` with the smallest change that works.
5. Say which tests were missing, and write at least one of them.

Talk aloud as you work, because the interviewer grades your reasoning as well as your fix. A green test run does not prove that the code is right.

**Commands:** Run these from the root of the bank.

```bash
# run the candidate against the tests
practicebank test i007 --target candidate

# restore the original candidate (this works once the card is committed)
git checkout -- coding/i007_subtree_deletion/ai_candidate.py
```

Do not open `ai_review_answers.md` or `solution.py` until you finish.
