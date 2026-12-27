# a001 AI review card

**Task:** The code is a small in-memory backend. It has a loan service, where users open, fund and repay loans from integer balances, and thirteen smaller services and functions. They cover password reset, throttling and keyword blocking, return risk, issues and comments, review moderation, watch lists, movie recommendations and search, return routing, actor notifications, blog posts and car rental. Every handler returns a status code and a body. The full contract is in `question.md`, and its Assumptions section is part of the contract.

**Situation:** An AI assistant produced `ai_candidate.py` from that contract. A teammate wants to merge it, and you are the reviewer. The file is long on purpose, so decide what to read first.

**Your job in 30 minutes:**

1. Read the code against `question.md`.
2. Find the problems.
3. Prove each one with a failing input, the output that you get and the expected output.
4. Fix each one with the smallest change that meets the contract.
5. Say which tests were missing from `test_solution.py`, and write them.

**Commands:** Run these from the root of the bank.

```bash
practicebank test a001 --target candidate
git checkout -- coding/a001_ai_assisted_repository_bug_fix/ai_candidate.py
```

The first command runs the candidate against the tests. The second command restores the original candidate, and it works once the card is committed. It discards your edits, so copy the file to another place first if you want to keep them.

**Rules:** Edit only `ai_candidate.py`, and put any new tests in a scratch file. Do not open `solution.py`, `solution.md` or `ai_review_answers.md` until you finish. Talk aloud as you work, because the interviewer grades how you check the code as well as what you find.
