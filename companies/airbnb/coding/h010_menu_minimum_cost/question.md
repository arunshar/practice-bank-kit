# h010: Menu bundles at the lowest total cost

**Metadata:** kind coding | topic dynamic programming on 1-D arrays and grids | roles SWE, MLE | level untagged | round onsite coding and tech screen, 45 minutes | reported May 2026 (last asked), Apr 2026 and Feb 2026 | mentions 3 | frequency low | difficulty medium

**Source:** This is a reported Airbnb interview (May 2026). The source gives the task, the input format, the overlap rule, the repeat rule, one worked example, one sample input, the size hint and the variant in which a bundle can be bought only once. This bank chose the function names, the tie-break and the error rules, and the Assumptions section lists each choice. The source says that the split stay question (h007) and the refund question (h020) often come from the same interview slot.

## Problem

A restaurant sells bundles. Each line of the menu is one bundle, which holds one or more foods and has a single price. You have a set of foods that you want to eat.

Find the smallest amount of money that gets you every food you want, and say which bundles you bought. Two bundles may share foods. You may buy the same bundle more than once. Foods that you did not ask for may come along, and they do no harm.

Write this function:

```python
def cheapest_order(menu, wanted):
    ...
```

- `menu` is a list of `(foods, price)` pairs. `foods` is a list of food names, and the price is a whole number.
- `wanted` is a collection of food names.
- The result is `(total, bundles)`. The source asks for the lowest total and the list of bundles to buy. This bank names a bundle by its position in `menu`, counted from 0, and lists the positions in ascending order.
- The result is `None` when no order can supply every wanted food.

## Examples

Example 1 and its total come from the source. The source gives the input of Example 2 without an answer, and this bank worked out the answer. Examples 3 to 6 are this bank's.

**Example 1 (source):** The menu is `[(["a", "b", "c"], 5), (["d", "e"], 2), (["a", "c"], 1)]` and `wanted = ["a", "c", "d"]`. The lowest total is 3, from the bundle with a and c for 1 and the bundle with d and e for 2. The result is `(3, [1, 2])`.

**Example 2 (source input):** The menu is `[(["burger"], 50), (["fries"], 30), (["burger", "wings"], 70)]` and `wanted = ["wings", "fries"]`. The result is `(100, [1, 2])`.

Examples 3 to 5 use this menu:

| Position | Foods | Price |
|---|---|---|
| 0 | burger | 500 |
| 1 | fries | 300 |
| 2 | cola | 200 |
| 3 | burger, fries | 700 |
| 4 | burger, fries, cola | 850 |
| 5 | fries, cola, salad | 450 |

**Example 3:** `wanted = ["burger", "fries", "cola"]` gives `(850, [4])`. The three single dishes cost 1000, and bundles 2 and 3 cost 900.

**Example 4:** `wanted = ["burger", "fries", "cola", "salad"]` gives `(950, [0, 5])`.

**Example 5:** `wanted = ["burger", "soup"]` gives `None`, because no bundle holds soup.

**Example 6:** The menu is `[(["soup", "bread"], 600), (["bread", "tea"], 650), (["tea"], 800)]` and `wanted = ["soup", "bread", "tea"]`. The answer is `(1250, [0, 1])`. The two bundles both hold bread, and that is allowed.

## Constraints

The source says that the interviewer usually limits the wish list to 3 foods when you ask, and sometimes to 15. It calls up to 20 foods practical. It states no limit for the menu. This bank uses these limits.

- There are up to 15 wanted foods and up to 300 bundles.
- A price is a whole number and is 0 or more.
- Food names are compared exactly, so `Cola` and `cola` are different foods.

## Variants

1. **Combo deals (title only):** The source also lists a coding problem about covering the menu items you desire at minimum cost with combo deals. Only its title was available. This bank reads it as the same problem on a menu that mixes single dishes with combos. Example 3 has that form, so `cheapest_order` answers it.
2. **Several portions of one food (this bank's extension):** You now want a number of portions of each food, for example two burgers and one cola. A food that appears twice in a bundle supplies two portions. Write `cheapest_order_with_counts(menu, wanted_counts)`, where `wanted_counts` maps a food name to its number of portions. `bundles` repeats a position once for each time you buy it. With the menu above, `{"burger": 2, "fries": 1}` gives `(1200, [0, 3])`, and `{"cola": 3}` gives `(600, [2, 2, 2])`.
3. **Each bundle only once (reported):** The source expects you to ask whether a bundle can be bought more than once, and to practice the version in which it cannot. First say what this change does to the base problem. Then solve it for portions with `cheapest_order_with_counts(menu, wanted_counts, each_once=True)`. With the menu above, `{"cola": 3}` now gives `(1500, [2, 4, 5])`, and `{"cola": 4}` gives `None`.
4. **Any cheapest order (this bank's label):** The source asks for one list of bundles and states no tie-break. Write `cheapest_order_any_tie(menu, wanted)`, which may return any order with the lowest total. It accepts at most 20 distinct wanted foods and raises `ValueError` above that.

## Follow-ups

Number 3 is reported. The source says that the interviewer expects a discussion of an approximate method for a long wish list. The others are this bank's practice questions.

1. In the base problem, does it ever help to buy the same bundle twice?
2. The menu has 100,000 bundles, but you still want only 12 foods. What changes?
3. The wish list is long, for example 40 foods. What can you do?
4. Many customers send different wish lists against the same menu. How do you serve them?
5. What changes if extra foods are not allowed, so the order must match the wish list exactly?

## Assumptions

The source settles the repeat rule, the overlap rule and the unwanted foods. Every choice below belongs to this bank, because the source leaves the point open.

1. **Food on no bundle:** The function returns `None` when a wanted food cannot be bought.
2. **Tie-break:** Among orders with the lowest total, `cheapest_order` and `cheapest_order_with_counts` return the one with the fewest bundles. If several remain, return the one whose ascending list of positions comes first in list order, so `[0, 3]` comes before `[1, 2]`.
3. **Empty wish list:** The answer is `(0, [])`. Portion counts that are all 0 give the same answer.
4. **Repeated names in the base problem:** A repeated name in `wanted` or in a bundle counts once. In variants 2 and 3, a repeated name in a bundle counts as one more portion.
5. **Free and empty bundles:** A price of 0 is valid. A bundle with no foods is valid, and it is never part of an answer.
6. **Bad input:** The function raises `ValueError` for a price that is negative or is not an `int` (a boolean included), and for a food name that is not a non-empty string. It does the same for a plain string where a collection of names belongs, and for a portion count that is negative or is not an `int`. Bad bundles raise even when the wish list is empty.
7. **Too many portions:** In variants 2 and 3, getting more portions than you asked for is allowed.
