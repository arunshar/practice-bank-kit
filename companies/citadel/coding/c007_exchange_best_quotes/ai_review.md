# c007 AI review card

**Task:** Orders for one stock arrive from many exchanges as `(exchange_id, price, quantity, order_type)` tuples. The class `MultiExchangeBook` keeps the total quantity at each exchange, side and price. It reports the best bid and best ask of one exchange with `get_exchange_bbo`, and the best bid and best ask of the whole market with `get_nbbo`. It also supports `add`, `set_level` and `get_quantity`. Updates and queries are both frequent. The full statement, the examples, the constraints and the assumptions are in `question.md`.

**Situation:** An AI assistant produced `ai_candidate.py` from that statement. Treat it as a pull request from a colleague who is sure that it is ready to merge.

**Your job in 30 minutes:**

1. Read the code and explain aloud how it works.
2. Find the problems.
3. Prove each problem with a failing input. State the output that you get and the output that you expect.
4. Fix each problem with the smallest change that you can defend.
5. Say which tests were missing, and write at least one of them.

**Commands:** Run these from the root of the bank.

- `practicebank test c007 --target candidate` runs the candidate against the tests.
- `git checkout -- coding/c007_exchange_best_quotes/ai_candidate.py` restores the candidate once the card is committed.

**Ground rules:** Try to read the code before you run the tests. Do not open `solution.py`, `solution.md` or `ai_review_answers.md` until you finish. Write your findings as you go, because the explanation counts as much as the fix.
