# k002 AI review card

**Task:** The code fills a block of fixed capacity from a pool of pending transactions. Part 1 takes whole transactions by the highest fee per unit of size. Part 2 lets a transaction name a parent that must also be in the block, and it ranks each transaction together with its missing ancestors. Two variants compute the largest possible fee and parse a pool from text. The full statement, the examples and the assumptions are in `question.md`. Treat the assumptions as part of the specification.

**Situation:** An AI assistant produced `ai_candidate.py` from that statement. It has the same public API as the reference solution. The author wants to merge it, and you are the reviewer.

**Your job in 30 minutes:**
1. Read the code before you run anything, and say what each part is meant to do.
2. Find the problems.
3. Prove each problem with a failing input, the output that the code gives and the output that the specification requires.
4. Fix each problem with the smallest change that is correct.
5. Say which tests were missing, and write them.

A green test run does not prove that the code is right, so compare the code with the statement as well.

**Commands:** Run these from the root of the bank.

```bash
# run the candidate against the tests
practicebank test k002 --target candidate

# restore the original candidate, once the card is committed
git checkout -- coding/k002_block_mining/ai_candidate.py
```

**Rules:** Do not open `ai_review_answers.md`, `solution.py` or `solution.md` before you finish. Explain your reasoning aloud, as you would to an interviewer.
