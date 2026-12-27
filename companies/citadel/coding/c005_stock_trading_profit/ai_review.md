# c005 AI review card

An AI assistant produced `ai_candidate.py` in answer to this question. You did not write it, and nobody has reviewed it yet. Your job is to decide whether it is correct, and to repair it where it is not.

## The task the assistant was given

A list holds one integer price per day for one stock. A trade buys one share and sells it on a later day, and you hold at most one share at a time. The module must return the best total profit in each of these settings:

- `max_profit_one_trade` allows at most one trade.
- `max_profit_any_trades` allows any number of trades.
- `max_profit_at_most_k` allows at most `k` trades.
- `max_profit_at_most_k_large` returns the same value and stays quick when the list and `k` are both large.
- `max_profit_with_rules` combines an optional trade limit, a fee per completed trade and an optional one-day cooldown after each sale.

`question.md` holds the full statement, the constraints and the assumptions. Treat it as the specification.

## Your job in 30 minutes

1. Read `ai_candidate.py` from top to bottom, and say aloud what each function claims to do.
2. Find the problems.
3. Prove each problem with a small failing input, the output that the code gives, and the expected output.
4. Fix each problem with the smallest change that you can defend.
5. Say which tests were missing, and write them.

A green test run does not prove that the code is correct, so keep reading after the tests pass. Do not open `solution.py`, `solution.md` or `ai_review_answers.md` until you finish.

## Commands

Run these from the root of the bank. This command runs the candidate against the tests:

```
practicebank test c005 --target candidate
```

This command restores the original candidate once the card is committed:

```
git checkout -- coding/c005_stock_trading_profit/ai_candidate.py
```
