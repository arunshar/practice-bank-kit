# h033: Pick properties for a group with the least spare capacity

**Kind:** coding | **Topic:** backtracking and recursion | **Difficulty:** medium | **Roles:** SWE | **Level:** untagged | **Round:** onsite coding, 45 minutes | **Reported:** May 2026 (last asked 25 May 2026) | **Mentions:** 1

**Source:** a reported Airbnb interview (May 2026). The page gives short requirements and a list of edge cases. It shows no examples, no signature and no size limits. It describes the task as an older booking or reservation prompt that has been in use for a long time.

## Problem

A large group wants to stay in one area, and it may book several properties together. Each property has a capacity, which is the number of guests that it can host. Each property can be booked at most once.

Write `best_combination(properties, group_size, neighborhood=None)`. Each item of `properties` is a `Property(property_id, neighborhood, capacity)`. The function returns the ids of a set of properties that can host the whole group, so the capacities must add up to at least `group_size`.

Several sets may be large enough. Rank them by these two rules, in this order:

1. The smallest total capacity wins, because it leaves the fewest empty places.
2. When total capacities are equal, the set with the fewest properties wins.

When `neighborhood` is given, only the properties of that neighborhood may be used. When no set is large enough, return `None`.

The source fixes the task and the two rules. The function name, the `Property` record and the `None` result are our choices.

## Examples

The source shows no examples. All of these are ours. Property ids are `p0`, `p1` and so on, in the order of the capacities. In rows 1 to 6, all properties are in one neighborhood.

| Row | Capacities | `group_size` | Result | Reason |
|---|---|---|---|---|
| 1 | [2, 3, 5, 9] | 8 | `["p1", "p2"]` | 3 + 5 is an exact fit. |
| 2 | [4, 6, 7] | 9 | `["p0", "p1"]` | The total is 10. The other pairs give 11 and 13. |
| 3 | [2, 3, 5, 10] | 10 | `["p3"]` | 2 + 3 + 5 also gives 10, but it uses three properties. |
| 4 | [6, 5, 4] | 7 | `["p1", "p2"]` | The totals of the pairs are 11, 10 and 9. |
| 5 | [2, 2, 2, 9] | 6 | `["p0", "p1", "p2"]` | A total of 6 beats 9, although it needs more properties. |
| 6 | [2, 3] | 6 | `None` | All properties together host only 5. |

Row 7 has two neighborhoods. The properties are `a` (Mission, 4), `b` (Sunset, 6) and `c` (Mission, 5), and `group_size` is 6.

| Row | `neighborhood` | Result | Reason |
|---|---|---|---|
| 7 | `None` | `["b"]` | It is an exact fit. |
| 7 | `"Mission"` | `["a", "c"]` | Neither Mission property is large enough alone. |
| 7 | `"Sunset"` | `["b"]` | |
| 7 | `"Marina"` | `None` | It has no properties. |

## Constraints

- The source gives no size limits. For practice, assume up to about 20 properties and capacities up to about 50 in the base problem.
- Capacities and `group_size` are integers of at least 1.
- The source suggests writing the solution in under 25 minutes, so that time remains for tests.

## Variants

The source has one optional part, the neighborhood filter, and it is already in the base signature. The three variants below are ours.

**Variant 1, long list:** `best_combination_long_list(properties, group_size, neighborhood=None)` has the same contract as the base function. It must stay fast for a few hundred properties and a group of about 1,000 guests. This must hold even when no exact fit exists.

**Variant 2, every best set:** `all_best_combinations(properties, group_size, neighborhood=None)` returns every set that ties for first place on both rules. For capacities [3, 5, 4, 4] and a group of 8, it returns `[["p0", "p1"], ["p2", "p3"]]`. It returns an empty list when no set is large enough.

**Variant 3, the two rules swapped:** `fewest_properties_combination(properties, group_size, neighborhood=None)` ranks by the fewest properties first and by the smallest total capacity second. In row 5 above, it returns `["p3"]`.

## Follow-ups

The source lists no follow-ups. These are ours.

1. The base function is slow on some inputs of 30 properties. What do such inputs look like?
2. What changes when there are 40 properties and the capacities are very large numbers?
3. How would you make the answer the same on every run when several sets tie on both rules?
4. How would you add dates, so that only properties free for the whole stay count?
5. How would you add a price and return the cheapest set that hosts the group?
6. What changes when the group accepts at most `k` properties?
7. How would you use this inside a live search page?

## Assumptions

The source does not settle points 1, 2 and 4 to 9, so each has a stated choice here.

1. **No solution:** The base function, Variant 1 and Variant 3 return `None`. Variant 2 returns `[]`.
2. **Ties on both rules:** Any one of the tied sets is a correct answer, except in Variant 2, which returns all of them.
3. **Exact fit:** A total equal to `group_size` is large enough.
4. **Order of ids:** The ids of a set are listed in input order. Variant 2 orders the sets by the input positions of their members, compared from left to right.
5. **Equal capacities:** Two properties with equal capacities are different properties. In Variant 2 they give different sets.
6. **Neighborhood:** The names must match exactly, including upper and lower case. A name that matches nothing gives the no-solution result. `None` means that every property can be used.
7. **Bad input:** A capacity or `group_size` that is below 1, not an integer, or a boolean raises `ValueError`. An empty or non-string id and a repeated id raise `ValueError` too. This check covers all properties, including those outside the chosen neighborhood.
8. **Empty list:** An empty property list is valid, and it has no solution.
9. **Input list:** The functions do not change `properties`.
