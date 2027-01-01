# h010 AI review card

**Task:** A restaurant sells bundles, and each bundle has one price and a list of foods. `cheapest_order(menu, wanted)` returns the lowest total that supplies every wanted food, together with the positions of the bundles bought. `cheapest_order_any_tie(menu, wanted)` may return any order with that total. `cheapest_order_with_counts(menu, wanted_counts, each_once=False)` solves the version in which the customer wants a number of portions of each food. Read `question.md` for the full statement, including the examples, the constraints and the assumptions.

**Situation:** An AI assistant produced `ai_candidate.py` from that statement. The code has not been reviewed. You decide whether it can be merged.

**Your job (30 minutes):**

1. Read `ai_candidate.py` and compare it with `question.md`.
2. Find the problems.
3. Prove each problem with a failing input, the output you got and the output you expected.
4. Fix each problem in `ai_candidate.py` with the smallest change that works.
5. Say which tests were missing or too weak, and write at least one new test.

Talk while you work, as you would in the interview. Read the code before you run the tests, because a passing test suite does not prove that the code is correct.

**Commands:** Run these from the root of the bank.

- `practicebank test h010 --target candidate` runs the candidate against the tests.
- `git checkout -- coding/h010_menu_minimum_cost/ai_candidate.py` restores the original candidate once the card is committed.

Open `ai_review_answers.md` only after you finish.
