# k033 AI review card

## The task

The code under review is a `FoodDeliverySystem` class that serves one user at a fixed point on a plane. It finds the cheapest and the nearest restaurant for an item. It answers order statistics over a time range, and it ranks the best orders and items. It also covers the variants: registration by calls, the average price of a dish, a shortest delivery route, and two budget baskets. The full statement, the rules and the assumptions are in [question.md](question.md).

An AI assistant produced [ai_candidate.py](ai_candidate.py) from that statement.

## Your job (30 minutes)

1. Read the code.
2. Find the problems.
3. Prove each problem with a failing input and the expected output.
4. Fix it.
5. Say which tests were missing.

## Commands

Run these from the bank's root folder.

```bash
practicebank test k033 --target candidate     # run the candidate against the tests
git checkout -- coding/k033_food_delivery_system/ai_candidate.py     # restore it once the card is committed
```

Do not open `ai_review_answers.md`, `solution.py` or `solution.md` until your time is up.
