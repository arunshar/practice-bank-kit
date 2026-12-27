# j007 AI review card

**Task:** A subscription service sends emails at set points of each subscription, such as the start, a number of days before the end, and the end itself. The program prints every email in the order it goes out. Users can change plan or renew while they are subscribed, and later emails must follow the new plan and the new end date. `question.md` has the full statement, the assumptions and the variants. Read it first, because the assumptions fix the rules for several events on one day.

**Situation:** An AI assistant wrote `ai_candidate.py` in answer to this prompt. It has the same public functions as the reference solution: `email_timeline`, `format_timeline` and `send_emails`. Nobody has reviewed it yet, and you decide whether it can ship.

**Your job (30 minutes):**

1. Read the code and say in a few sentences how it works.
2. Find the problems. Check the code against every rule in `question.md` and against the claims in its own docstrings.
3. Prove each problem with a small failing input, the output you got and the output you expected.
4. Fix each problem in `ai_candidate.py` with the smallest change that you can defend.
5. Say which tests were missing, and write them.

Read the code before you run the tests. The tests may not show every problem, so a passing run does not finish the job.

**Commands:** Run these from the root of the bank.

```
practicebank test j007 --target candidate
git checkout -- coding/j007_email_subscription_scheduler/ai_candidate.py
```

The first command runs the candidate against the tests. The second command restores the original candidate once the card is committed, so that you can practice again.

Open `ai_review_answers.md` only after you finish.
