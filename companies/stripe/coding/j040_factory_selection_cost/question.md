# j040: Factory selection at the lowest total cost

- **Kind:** coding
- **Topic:** dynamic programming on 1-D arrays and grids
- **Roles:** SWE
- **Level:** not tagged in the source
- **Round:** phone screen, 45 minutes, medium difficulty
- **Reported month:** not tagged in the source
- **Mentions:** 1 (a single report)
- **Source:** a reported Stripe interview

**What the source shows:** Only a short, cut-off summary was available. It gives the grid, the pair stored for each factory, the rule of one factory per type, and a later stage that adds transit distance between factories. The exact cost rules, the signatures, the examples, the constraints and the follow-ups below are reconstructed for practice.

## Problem

A company needs one factory of every type. You get a 2D grid `grid`. Row `t` lists the candidate factories of type `t`, and rows may have different lengths. Each candidate is a pair `(distance_from_origin, build_cost)`. The distance says where the site lies along one road that starts at the origin.

Pick exactly one candidate from every row so that the total cost is as low as possible.

**Part 1:** The total is the sum of the chosen build costs. Write `cheapest_build_total(grid)`, which returns the lowest total.

**Part 2:** Goods now pass through the types in row order, from row 0 to the last row. Moving goods between the chosen sites of two neighboring rows costs the absolute difference of their distances from the origin. The total is the sum of the chosen build costs plus all of these transit costs. Write `min_total_cost(grid)`, which returns the lowest total.

## Examples

All of these examples are mine, because the source shows none.

Example 1:

```text
grid = [
    [(0, 5), (10, 1)],
    [(1, 4), (20, 3)],
    [(11, 5), (2, 6)],
]
Part 1: 9     (1 + 3 + 5)
Part 2: 17    (build 5 + 4 + 6, transit 1 + 1)
```

The Part 1 choice would cost 9 + 10 + 9 = 28 under the Part 2 rule.

Example 2:

```text
grid = [[(0, 1)], [(9, 1)], [(1, 1)]]
Part 1: 3
Part 2: 20    (build 3, transit 9 + 8)
```

Example 3:

```text
grid = [[(7, 4), (100, 2)]]
Part 1: 2
Part 2: 2     (one type needs no transit)
```

## Constraints

The source shows no limits. Practice with these:

- The grid has up to 1,000 rows and up to 200,000 candidates in total.
- One row may hold up to 100,000 candidates.
- Distances and build costs are integers of at least 0.
- Candidates within a row come in no particular order.
- For Variant 5, neighboring rows form at most 5,000,000 pairs in total. For Variant 6, the grid has at most 3,000 candidates in total.

## Variants

These variants are mine. The source shows none.

1. **Distance counts in Part 1:** Each chosen site also pays its own distance from the origin. Call `cheapest_build_total(grid, count_distance=True)`.
2. **Transit rate:** Each unit of distance costs `transit_rate` instead of 1. Call `min_total_cost(grid, transit_rate=r)`.
3. **Return the plan:** `min_cost_plan(grid)` returns the lowest Part 2 total and the chosen column index in every row. For Example 1 the answer is `(17, [0, 0, 1])`.
4. **Trip from the origin:** Goods start at the origin, and optionally go back there at the end. Write `min_cost_with_origin(grid, return_to_origin=False)`. Example 1 gives 17 one way and 19 with the return.
5. **Arbitrary transit prices:** Transit comes from a function `transit(t, i, j)`, the price from candidate `i` of row `t` to candidate `j` of row `t + 1`. Write `min_cost_with_transit(grid, transit)`.
6. **Free visiting order:** Goods may pass through the types in any order and may start at any chosen site. Write `min_cost_any_order(grid)`. Example 2 then gives 12.

## Follow-ups

These follow-ups are mine. The source shows none.

1. Why does picking the cheapest candidate in every row fail in Part 2?
2. What changes when one row holds 100,000 candidates?
3. Rows arrive one at a time from a stream. How much must you keep?
4. The sites are points on a map. Is the absolute difference of distances still right?
5. One candidate's build cost changes many times, and you must report the new total after each change. What would you do?
6. How would you test this code?

## Assumptions

- **Part 1 cost:** The source does not say how distance enters the first stage. Part 1 ignores distance, and Variant 1 covers the other reading.
- **Transit rule:** The source text is cut off here. Transit is the absolute difference of the two distances, and one unit of distance costs one unit of money.
- **Visiting order:** Types are visited in row order. Variant 6 drops this rule.
- **Origin:** Reaching the first site is free in Part 2. Variant 4 charges for it.
- **Ties:** Totals do not depend on ties. `min_cost_plan` returns the lexicographically smallest list of column indices among all optimal plans.
- **Touching sites:** Two sites at the same distance have a transit cost of 0. Sites of different types may share a location.
- **Empty grid:** No types means a total of 0 and an empty plan.
- **Empty row:** A type without candidates cannot be satisfied, so every function raises `ValueError`.
- **Bad values:** A negative or non-integer distance, build cost or transit rate raises `ValueError`. A candidate that is not a pair also raises `ValueError`. Booleans count as non-integers.
- **Transit function:** `transit` returns an integer, and its values are not checked.
