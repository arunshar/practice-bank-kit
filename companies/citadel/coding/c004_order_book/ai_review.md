# c004 AI review card

**Setup:** An AI assistant produced `ai_candidate.py` from the prompt in `question.md`. The code reads well, and nobody has checked it yet. You are the reviewer who decides whether it can ship.

**Task given to the assistant:** Build a limit order book for one symbol. `OrderBook` stores resting buy and sell orders, cancels them by id, and reports the best prices and the volume at the best prices. `BoundedOrderBook` does the same job when every price lies in a known closed range. `MatchingEngine` trades each incoming order against the other side and rests what is left. Its `fifo_percent` setting chooses between time priority, pro-rata sharing and a mix of the two. The full statement, the examples and the exact rules are in `question.md`. The section named Assumptions is part of the specification.

**Your job in 30 minutes:**

1. Read `ai_candidate.py` against the rules in `question.md`, and say aloud what you check.
2. Find the problems.
3. Prove each problem with a small failing input. State the output that the code gives and the output that the rules require.
4. Fix each problem in `ai_candidate.py` with the smallest change that you can defend.
5. Say which tests were missing, and write them.

**Suggested pace:** Spend about 10 minutes on reading, 15 minutes on proofs and fixes, and 5 minutes on tests and a short summary. Try to read the code before you run the tests.

**Commands:** Run these from the root of the bank.

- `practicebank test c004 --target candidate` runs the candidate against the tests in `test_solution.py`.
- `git checkout -- coding/c004_order_book/ai_candidate.py` restores the original candidate once the card is committed. It discards your edits to that file.

**Rules:** Do not open `solution.py`, `solution.md` or `ai_review_answers.md` until you finish. Keep the public names and signatures as they are.
