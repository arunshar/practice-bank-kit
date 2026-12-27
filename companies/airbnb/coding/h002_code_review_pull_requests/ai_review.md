# h002 AI review card

**Task:** An earlier review rejected four pull requests, and someone asked an AI assistant to write the corrected code. The result is one Python module with the same functions and classes as the rewrite in Part 2 of the question. It covers these areas:

- a paged listing search with a pager count and a rating summary
- a payout job that talks to an unreliable payment provider
- a service that holds the nights of a listing while a guest pays, shared by many threads and web servers
- a coroutine that messages guests and reports the failures
- the night count and the total price of a quote

The full statement is in `question.md`. Read the contract table under "Variants" and the rules under "Assumptions" first, because they decide what counts as wrong.

**The code:** An AI assistant produced `ai_candidate.py`. It reads well, and its author says that it is ready to merge. Nobody has reviewed it.

**Your job in 30 minutes:**

1. Read `ai_candidate.py` against the contract and note everything that looks wrong.
2. Prove each problem with a failing input, the output that you get, and the output that you expect.
3. Fix each problem with the smallest change that you can defend.
4. Say which tests were missing, and write them.

Read the code before you run the tests, because the real round grades how you find problems. Say your reasoning aloud as you go. A passing test suite does not prove that the code is right.

**Commands:** Run these from the root of the bank.

```text
practicebank test h002 --target candidate
git checkout -- coding/h002_code_review_pull_requests/ai_candidate.py
```

The first command runs the candidate against the tests. The second one restores the original candidate, and it works once the card is committed. It discards your edits, so save them first if you want to keep them.

Open `ai_review_answers.md` only after you finish.
