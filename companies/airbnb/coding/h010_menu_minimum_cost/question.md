# h010: Menu bundles at the lowest total cost

**Metadata:** kind coding | topic dynamic programming on 1-D arrays and grids | roles SWE, MLE | level untagged | round 45 minutes, stage not shown | reported month not shown (before May 2026) | mentions 3 | difficulty medium (this bank's estimate)

**Source:** This is a reported Airbnb interview (month not shown). Only a two-sentence summary was available. It gives the task, the overlap rule and the repeat rule. This bank chose the signatures, the examples, the limits and the tie-break, and the Assumptions section lists each choice.

## Problem

A restaurant sells bundles. Each line of the menu is one bundle, which holds one or more foods and has a single price. You have a set of foods that you want to eat.

Find the smallest amount of money that gets you every food you want, and say which bundles you bought. Two bundles may share foods. You may buy the same bundle more than once. Foods that you did not ask for may come along, and they do no harm.

Write this function:

```python
def cheapest_order(menu, wanted):
    ...
```

- `menu` is a list of `(price, foods)` pairs. The price is a whole number of cents, and `foods` is a list of food names.
- `wanted` is a collection of food names.
- The result is `(total, bundles)`. `bundles` lists the positions in `menu` of the bundles you bought, counted from 0 and in ascending order.
- The result is `None` when no order can supply every wanted food.

## Examples

The source shows no examples. All of these are this bank's.

Examples 1 to 3 use this menu:

| Position | Price | Foods |
|---|---|---|
| 0 | 500 | burger |
| 1 | 300 | fries |
| 2 | 200 | cola |
| 3 | 700 | burger, fries |
| 4 | 850 | burger, fries, cola |
| 5 | 450 | fries, cola, salad |

**Example 1:** `wanted = ["burger", "fries", "cola"]` gives `(850, [4])`. The three single dishes cost 1000, and bundles 2 and 3 cost 900.

**Example 2:** `wanted = ["burger", "fries", "cola", "salad"]` gives `(950, [0, 5])`.

**Example 3:** `wanted = ["burger", "soup"]` gives `None`, because no bundle holds soup.

**Example 4:** The menu is `[(600, ["soup", "bread"]), (650, ["bread", "tea"]), (800, ["tea"])]` and `wanted = ["soup", "bread", "tea"]`. The answer is `(1250, [0, 1])`. The two bundles both hold bread, and that is allowed.

## Constraints

The source states no limits. This bank uses these.

- There are up to 12 wanted foods and up to 300 bundles.
- A price is a whole number of cents and is 0 or more.
- Food names are compared exactly, so `Cola` and `cola` are different foods.

## Variants

1. **Combo deals (title only):** The source also lists a coding problem about covering the menu items you desire at minimum cost with combo deals. Only its title was available. This bank reads it as the same problem on a menu that mixes single dishes with combos. Example 1 has that form, so `cheapest_order` answers it.
2. **Several portions of one food (this bank's extension):** You now want a number of portions of each food, for example two burgers and one cola. A food that appears twice in a bundle supplies two portions. Write `cheapest_order_with_counts(menu, wanted_counts)`, where `wanted_counts` maps a food name to its number of portions. `bundles` repeats a position once for each time you buy it. With the menu above, `{"burger": 2, "fries": 1}` gives `(1200, [0, 3])`, and `{"cola": 3}` gives `(600, [2, 2, 2])`.

## Follow-ups

The source shows no follow-ups. These are this bank's practice questions.

1. In the base problem, does it ever help to buy the same bundle twice?
2. The menu has 100,000 bundles, but you still want only 12 foods. What changes?
3. You want 40 foods. What can you do?
4. Many customers send different wish lists against the same menu. How do you serve them?
5. What changes if extra foods are not allowed, so the order must match the wish list exactly?

## Assumptions

Every choice below belongs to this bank, because the source leaves the point open.

1. **Food on no bundle:** The function returns `None` when a wanted food cannot be bought.
2. **Tie-break:** Among orders with the lowest total, return the one with the fewest bundles. If several remain, return the one whose ascending list of positions comes first in list order, so `[0, 3]` comes before `[1, 2]`.
3. **Empty wish list:** The answer is `(0, [])`. Portion counts that are all 0 give the same answer.
4. **Repeated names in the base problem:** A repeated name in `wanted` or in a bundle counts once. In variant 2, a repeated name in a bundle counts as one more portion.
5. **Free and empty bundles:** A price of 0 is valid. A bundle with no foods is valid, and it is never part of an answer.
6. **Bad input:** The function raises `ValueError` for a price that is negative or is not an `int` (a boolean included), and for a food name that is not a non-empty string. It does the same for a plain string where a collection of names belongs, and for a portion count that is negative or is not an `int`. Bad bundles raise even when the wish list is empty.
7. **Too many portions:** In variant 2, getting more portions than you asked for is allowed.
