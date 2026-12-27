# d006 AI review card

**Setting:** An AI assistant produced `ai_candidate.py` for this question. A teammate wants to merge it, and you are the reviewer. The code reads well, but nobody has checked it.

**The task that the assistant was given:** Write the page logic for a restaurant menu that loads from an API. The code checks the payload, formats prices, lists the filter buttons, filters records by a response field and decides which categories are open at a given minute. A category may set its own filter rule. It then builds the sections with their "See more" and "See less" controls, and it works out how many cards fit in a row. A `MenuPage` class holds the state between clicks and API responses. The full statement, with its assumptions, is in [question.md](question.md). The docstrings in the code describe the page messages.

**Your job, in 30 minutes:**

1. Read the code before you run anything. Compare it with the rules and the assumptions in question.md.
2. Find the problems.
3. Prove each one. Write the smallest failing input, the output that the code gives and the output that you expect.
4. Fix each problem with the smallest safe change.
5. Say which tests were missing, and write them.

Talk while you work, as you would in the interview. Say what you checked and found correct, too. Passing tests do not prove that the code is right.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```bash
practicebank test d006 --target candidate
```

Restore the original candidate, once the card is committed:

```bash
git checkout -- coding/d006_menu_page_from_mockup/ai_candidate.py
```

**When you finish:** Compare your notes with [ai_review_answers.md](ai_review_answers.md). Do not open that file earlier.
