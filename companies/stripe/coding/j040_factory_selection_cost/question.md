# j040: Factory selection at the lowest total cost

- **Kind:** coding
- **Topic:** dynamic programming on 1-D arrays and grids
- **Roles:** SWE
- **Level:** not tagged in the source
- **Round:** phone screen, 45 minutes, medium difficulty
- **Reported month:** April 2026
- **Mentions:** 1 (a single report)
- **Source:** a reported Stripe interview (Apr 2026)

**What the source shows:** The input format, the two function names, the four parts and the examples for Parts 1, 2 and 4 come from it. The variants and the other examples are mine.

**Round context:** One candidate completed two parts, did not finish Part 3 in time and was rejected. The feedback put readable code above the best running time. The interviewer also gives a hint: do not solve Part 3 while you are still in Part 2.

## Problem

A product passes through several production stages in order. You receive `stages`, a list with one entry per stage. Each entry lists the factories that can do this stage, and entries may have different lengths. A factory is a pair `[build_cost, position]`. The position is a point on a straight railway line.

Choose exactly one factory for every stage so that the total cost is as low as possible.

**Part 1:** The total is the sum of the chosen build costs. Positions do not matter.

**Part 2:** Goods now travel between the chosen factories of two neighboring stages. This transit costs the absolute difference of the two positions. The first stage has no incoming transit. The total is the sum of the chosen build costs plus all transit costs. In this part the input has exactly 3 stages.

**Part 3:** The rule is the same as in Part 2, and the number of stages is now arbitrary.

**Part 4:** You must leave out exactly one stage. Its two neighbors then follow each other directly, so transit is measured between the factories that you chose for them. Return the lowest total over all stages that could be left out.

The source uses these two signatures, and both functions return an integer:

```python
def find_minimum_cost(stages): ...            # Parts 1 to 3
def find_minimum_cost_skip_one(stages): ...   # Part 4
```

Part 1 and Part 3 give different answers for the same input when positions differ. This bank therefore gives Part 1 its own name, `cheapest_build_total(stages)`, and `find_minimum_cost` follows the rule of Parts 2 and 3.

## Examples

Examples 1 to 3 come from the source. Examples 4 and 5 are mine.

**Example 1, Part 1:** the answer is 40, from 10 + 25 + 5.

```text
stages = [
    [[10, 0], [20, 0], [35, 0]],
    [[35, 0], [50, 0], [25, 0]],
    [[30, 0], [5, 0], [40, 0]],
]
```

**Example 2, Part 2:** the answer is 51. The build cost is 30 + 10 + 5 = 45. The transit cost is |1 - 5| + |5 - 3| = 6.

```text
stages = [
    [[100, 2], [50, 0], [30, 1]],
    [[100, 1], [20, 2], [10, 5]],
    [[10, 1], [12, 1], [5, 3]],
]
```

**Example 3, Part 4:** the answer is 32.

```text
stages = [
    [[10, 0], [20, 2]],
    [[100, 5]],
    [[15, 1], [25, 3]],
    [[5, 2], [15, 0]],
]
```

The second stage is left out. The choices `[10, 0]`, `[15, 1]` and `[5, 2]` have a build cost of 30 and a transit cost of |0 - 1| + |1 - 2| = 2.

**Example 4:** the cheapest factories are not always part of the best plan.

```text
stages = [
    [[5, 0], [1, 10]],
    [[4, 1], [3, 20]],
    [[5, 11], [6, 2]],
]
Part 1: 9     (1 + 3 + 5)
Part 3: 17    (build 5 + 4 + 6, transit 1 + 1)
```

The Part 1 choice would cost 9 + 10 + 9 = 28 under the Part 3 rule.

**Example 5:** `stages = [[[7, 3]], [[4, 100], [9, 1]]]` gives 4 in Part 4. One stage is left, so there is no transit.

## Constraints

The source shows no limits, and it asks you to clarify them. Practice with these:

- There are up to 1,000 stages and up to 200,000 factories in total.
- One stage may hold up to 100,000 factories.
- Build costs are integers of at least 0. Positions are integers and may be negative.
- Factories within a stage come in no particular order.
- For Variant 5, neighboring stages form at most 5,000,000 pairs in total. For Variant 6, there are at most 3,000 factories in total.

## Variants

These variants are mine. The source shows none beyond the four parts.

1. **Price every skip:** Write `cost_per_skip(stages)`. Entry `s` of the returned list is the lowest total when stage `s` is left out. Example 3 gives `[125, 32, 123, 134]`.
2. **Transit rate:** Each unit of distance costs `transit_rate` instead of 1. Call `find_minimum_cost(stages, transit_rate=r)`.
3. **Return the plan:** `min_cost_plan(stages)` returns the lowest Part 3 total and the chosen factory index in every stage. For Example 2 the answer is `(51, [2, 2, 2])`.
4. **Trip from the origin:** Goods start at position 0, and optionally go back there at the end. Write `min_cost_with_origin(stages, return_to_origin=False)`. Example 4 gives 17 one way and 19 with the return.
5. **Arbitrary transit prices:** Transit comes from a function `transit(t, i, j)`, the price from factory `i` of stage `t` to factory `j` of stage `t + 1`. Write `min_cost_with_transit(stages, transit)`.
6. **Free order of stages:** Goods may pass through the stages in any order and may start at any chosen factory. Write `min_cost_any_order(stages)`. The input `[[[1, 0]], [[1, 9]], [[1, 1]]]` costs 20 in the given order and 12 in the best order.

## Follow-ups

The source raises the first three as discussion points. The others are mine.

1. (Source) Can Part 1 be faster than one look at every factory?
2. (Source) Part 4 can rerun Part 3 once for every stage. How do you avoid these reruns?
3. (Source) One stage holds very many factories. How do you avoid comparing every pair?
4. Why does picking the cheapest factory in every stage fail in Part 2?
5. Stages arrive one at a time from a stream. How much must you keep?
6. The factories are points on a map. Is the absolute difference of positions still right?
7. One factory's build cost changes many times, and you must report the new total after each change. What would you do?
8. How would you test this code?

## Assumptions

- **No stages:** The total is 0 and the plan is empty, as in the source.
- **Part 4 with few stages:** Zero stages and one stage give 0, as in the source. With two stages, one is left and transit is 0.
- **Which stage may be left out:** Any stage may be left out, and this includes the first and the last. The source calls this the usual answer and tells you to confirm it.
- **Same position:** Two factories at the same position have a transit cost of 0. The source tells you to ask whether this can happen.
- **Ties:** Totals do not depend on ties. `min_cost_plan` returns the lexicographically smallest list of factory indices among all optimal plans.
- **Empty stage:** A stage without factories raises `ValueError` in every function, also in Part 4.
- **Bad values:** A negative build cost, a value that is not an integer, or a negative transit rate raises `ValueError`. A factory that is not a pair also raises `ValueError`. Booleans count as non-integers.
- **Origin:** Reaching the first factory is free in Parts 2 to 4. Variant 4 charges for it.
- **Transit function:** `transit` returns an integer, and its values are not checked.
