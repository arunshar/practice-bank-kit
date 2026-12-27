# j009 AI review card

**Task:** A chat product bills each user once a month from a list of session strings. Pay-as-you-go sessions pay for whole blocks of 100 tokens. Fixed sessions bring a monthly fee, some included tokens, and block prices for the tokens above the included amounts. When a user has both kinds of session, the fee and the included amounts shrink to the share of fixed sessions. The module has one function for all the rules and two functions for the earlier levels. The full statement, with its examples and assumptions, is in `question.md`.

**The code:** An AI assistant produced `ai_candidate.py` as its answer to this prompt. Nobody has reviewed it yet.

**Your job, in 30 minutes:**

1. Read `question.md` first, and then read `ai_candidate.py` from top to bottom.
2. Find the problems.
3. Prove each problem with a failing input. Write down the expected output and the output that you got.
4. Fix each problem with a small change.
5. Say which tests were missing from `test_solution.py`.

Speak your reasoning aloud, as you would in the interview. Keep `solution.py`, `solution.md` and `ai_review_answers.md` closed until you finish.

**Commands:** Run these from the root of the bank.

This command runs the candidate against the tests:

```
practicebank test j009 --target candidate
```

This command restores the original candidate after your edits, once the card is committed:

```
git checkout -- coding/j009_chat_token_billing/ai_candidate.py
```
