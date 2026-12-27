# l051: AI Coding: distance to the nearest supply point on a location graph

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Roles:** SWE | **Level:** Staff | **Round:** onsite AI Coding | **Reported month:** Aug 2026 | **Difficulty:** untagged | **Mentions:** 1 report, also named in the trends report

**Source:** a reported LinkedIn interview (Aug 2026). The candidate gave only a short summary of the task. The exact input format, the limits and the example come from a generalized version that the source page adds, so the real prompt may differ. The candidate called the real prompt complex, because its story used many unfamiliar terms, such as parachuting and retreating.

## Problem

A map has `n` locations with the labels `0` to `n - 1`. Some pairs of locations are joined by a route. Every route can be used in both directions and has length 1. Some of the locations hold supplies.

**The reported task:** a parachute lands at one location. Find the distance from there to the closest location with supplies. Write `landing_distance(n, routes, supplies, landing)`.

**The general task:** answer the same question for every location at once. Write `nearest_supply_distances(n, routes, supplies)`. It returns a list of `n` integers, and entry `i` is the distance from location `i` to its closest supply.

In both functions, the answer is `-1` when no supply can be reached.

**The text form:** the general version reads plain text. Write `solve_text(text)`, which takes the whole input and returns the output line.

- The first line holds three integers `n m k`: the number of locations, routes and supply locations.
- The second line holds the `k` supply labels.
- Each of the next `m` lines holds two labels `u v`, which are the ends of one route.
- The output is the `n` answers in label order, separated by single spaces.

The function names are mine.

## Examples

**Example 1 (from the source):**

```text
input
6 5 2
1 5
0 1
1 2
2 3
3 4
4 5

output
1 0 1 2 1 0
```

**Example 2 (mine):** Locations 3 and 4 are joined to each other, but no supply can be reached from them.

```text
input
5 3 1
0
0 1
1 2
3 4

output
0 1 2 -1 -1
```

**Example 3 (mine):** On the map of Example 1, `landing_distance` with `landing = 3` returns `2`. On the map of Example 2, `landing = 4` returns `-1`.

## Constraints

These limits come from the source page:

- $1 \le n \le 2 \cdot 10^5$
- $0 \le m \le 4 \cdot 10^5$
- $1 \le k \le n$
- Every label is between $0$ and $n - 1$.
- No route appears twice, and no route joins a location to itself.

## Variants

**Variant 1: the second question of the round (from the source, one hint only):** The round had a harder second question. The candidate remembered only that it required turning the graph into a tree, and could not state the task. The version below is my own practice task, and it is not the reported question.

A troop must retreat from location `a` to location `b`. A route is critical for that pair when every way from `a` to `b` uses it, so losing that one route cuts the pair apart. Write `critical_route_counts(n, routes, queries)`. For each query `(a, b)`, return the number of critical routes, or `-1` when `b` cannot be reached from `a` at all. There can be up to $2 \cdot 10^5$ queries.

My example has `n = 8` and the routes `0-1, 1-2, 2-0, 2-3, 3-4, 4-5, 5-3, 5-6`.

| Query | Answer | Reason |
|---|---|---|
| `(0, 1)` | 0 | There is a second way through location 2. |
| `(0, 4)` | 1 | Only `2-3` cannot be avoided. |
| `(1, 6)` | 2 | Both `2-3` and `5-6` are needed. |
| `(6, 6)` | 0 | The troop is already there. |
| `(0, 7)` | -1 | Location 7 has no routes. |

## Follow-ups

1. **No AI for the second question (from the source):** The candidate let the assistant supply the algorithm in the first question. The interviewer then asked for the second one to be solved without AI. How do you prepare for that switch, and how do you work after it?
2. **Which supply, and which way (mine):** Write `supply_directions(n, routes, supplies)`. For each location, return the pair `(supply, next_stop)`, or `None` when no supply can be reached.
3. **Routes with lengths (mine):** Each route is now `(u, v, length)` with a non-negative integer length. Write `weighted_supply_distances(n, routes, supplies)`.
4. **One landing or many (mine):** When would you answer a single landing directly, and when would you prepare the answers for the whole map?
5. **One-way routes (mine):** What changes when a route can be used only from `u` to `v`?
6. **New supplies arrive (mine):** Supplies are dropped at more locations over time. How do you keep the answers up to date? What if a supply runs out?
7. **A huge map (mine):** What changes when the routes do not fit in the memory of one machine?

## Assumptions

1. **Zero distance:** a location that holds supplies has the answer 0. This covers a parachute that lands on a supply.
2. **Unreachable:** the answer is `-1`. In `supply_directions` it is `None`.
3. **No supplies:** the source promises at least one. An empty supply list is accepted here, and every answer is then `-1`.
4. **Repeated supplies:** a label that appears twice in the supply list counts once.
5. **Repeated routes and self-loops:** the source rules them out. They are accepted here, because they never change a distance. In `critical_route_counts`, two copies of a route back each other up, so neither copy is critical.
6. **Ties between supplies:** the distance functions need no tie rule. `supply_directions` picks the smallest supply label among the closest ones. It then picks the smallest `next_stop` that lies on a shortest way to that supply.
7. **Next stop at a supply:** a location with supplies returns `(itself, itself)`.
8. **Zero-length routes:** Follow-up 3 allows them. A location without supplies can then have the answer 0.
9. **Bad input:** `n` below 1, a label outside `0` to `n - 1`, a negative length, or a value that is not an integer raises `ValueError`. Negative labels are rejected, and so are `True` and `False`.
10. **Bad text:** `solve_text` splits on whitespace, so line breaks and extra blanks do not matter. It accepts only the ten ASCII digits. A wrong number of values raises `ValueError`.
11. **Inputs stay unchanged:** no function changes its arguments.
