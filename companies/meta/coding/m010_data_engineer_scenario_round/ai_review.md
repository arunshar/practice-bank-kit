# m010 AI review card

**Task:** A live video product lets viewers tip creators, and one tip can be refunded in several parts. The code must do three things. The full rules, examples and assumptions are in `question.md`.

1. `fixed_daily_tip_sql()` returns the repaired daily report query. The report has one row per real creator and calendar day, with gross, refund and net cents, the number of tippers, and a seven-day net total.
2. `first_overspend_alerts(tips, limit_cents, window_hours=24)` returns the first moment at which each viewer's settled tips inside a sliding window go over the limit.
3. `values_only_current_user_has(current_user, values_by_user)` returns the sorted values that only the current user has.

**What you get:** An AI assistant produced `ai_candidate.py` from that prompt. It looks finished, but nobody has reviewed it. `SCHEMA_SQL` and `BROKEN_DAILY_TIP_SQL` are copied from the prompt as inputs. Do not review or repair those two strings.

**Your job in 30 minutes:**

1. Read the code against every rule in `question.md` before you run anything.
2. Find the problems.
3. Prove each problem with a small failing input, the output that the code gives, and the output that you expect.
4. Fix each problem with the smallest change that is correct.
5. Say which tests were missing, and write them.

Passing tests do not prove that the code follows every rule, so keep checking the rules after the tests are green.

**Commands:** Run these from the root of the bank.

```
practicebank test m010 --target candidate
git checkout -- coding/m010_data_engineer_scenario_round/ai_candidate.py
```

The first command runs the candidate against the tests. The second command restores the original candidate once the card is committed.

Open `ai_review_answers.md` only after you finish.
