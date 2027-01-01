# g108: Minimum total toll when driving against one-way roads

**Metadata:** kind coding, topic shortest paths and grid search, roles software engineer, level not stated for the toll problem and L4 for variant 1, round technical phone screen for the toll problem and onsite coding for variant 1, reported Nov 2026 (toll problem) and Jul 2026 (variant 1), mentions 2, frequency label single report for variant 1, difficulty medium for variant 1.

**Source:** two reported Google interviews (Nov 2026 for the toll problem and Jul 2026 for variant 1).

## Problem

A map has `n` junctions and `m` one-way roads. Each road is a triple `(u, v, c)`: it points from `u` to `v` and carries a toll `c` that is zero or more.

You may drive a road in either direction. Driving from `u` to `v` follows the road and costs nothing. Driving from `v` to `u` goes against the road and costs `c`. You pay the toll each time you go against a road.

Given a start junction `s` and a target junction `t`, find the smallest total toll for a trip from `s` to `t`. Return `0` when `s` equals `t`. Return `-1` when no trip reaches `t`.

**Input format:** The first line holds `n m`. Each of the next `m` lines holds `u v c`. The last line holds `s t`.

**Output:** one integer.

The reported page presents this as an extension of an earlier problem, and that earlier problem was not shown. Variant 1 below is probably that problem. Its source example uses the same four roads, the same start and the same target as example 1, without the tolls. No page states the link.

## Examples

The first example comes from the source. The other two are mine. The example for variant 1 is in the Variants section.

**Example 1 (source):**

```
5 4
0 1 5
2 1 3
2 3 4
4 3 7
0 4
```

Output: `10`. The trip visits 0, 1, 2, 3, 4. It goes against two roads and pays 3 and 7.

**Example 2 (mine):**

```
3 1
0 1 4
0 2
```

Output: `-1`. No road touches junction 2.

**Example 3 (mine):**

```
3 3
1 0 9
1 2 0
2 0 0
0 1
```

Output: `0`. The direct move from 0 to 1 pays 9. The trip 0, 2, 1 goes against two roads with toll 0.

## Constraints

The source marks these limits as assumed, so they are not confirmed.

- `1 <= n, m <= 10^5`
- `0 <= c <= 10^9`

## Variants

The first variant is a reported question with its own page. I wrote the other two for practice.

### Variant 1: count the wrong-way moves (reported)

A directed graph has `n` nodes, and each edge `[u, v]` points from `u` to `v`. Edges can be crossed both ways. Going with the arrow is free, and going against it costs `1`. Return the smallest total cost of a path from `start` to `end`. The practice function is `min_wrong_way_moves(n, roads, s, t)`.

**Example (source):**

```text
n = 5
edges = [[0, 1], [2, 1], [2, 3], [4, 3]]
start = 0
end = 4
```

Output: `2`. The path 0, 1, 2, 3, 4 costs 0 + 1 + 0 + 1.

**Required discussion (source):** Show why a search that only counts edges can give a wrong answer. Then compare your method with the standard method for graphs with any non-negative weights, in both the proof and the cost. `solution.md` names both methods.

**Target (source):** Time and space should both be linear, which means `O(n + m)`.

**Cases to test (source):** The list holds an `end` that cannot be reached, parallel edges, cycles, and `start` equal to `end`.

The source does not say what to return when `end` cannot be reached. This bank returns `-1`, as in the toll problem. The source gives no limits on `n` and `m` for this variant.

### Practice variants (mine)

2. **Return the trip (mine):** Return the smallest total toll and one list of junctions that achieves it.
3. **Read the text format (mine):** Take the whole input as one string in the format above and return the answer.

## Follow-ups

The page for the toll problem shows no follow-ups. I wrote these for practice.

1. Why is it not enough to count the number of roads on the trip?
2. How large can the answer be, and what does that mean in C++ or Java?
3. What changes if a toll can be negative?
4. The start stays the same and there are many targets. What do you do?
5. What changes if following a road also has a cost?
6. Many roads can be driven for free in a loop. Can you use that to shrink the map?

## Assumptions

Each item is a choice that I made where the source is silent or unconfirmed.

- Junctions are numbered `0` to `n - 1`. The source example fits this, but the source does not state it.
- A label outside that range is an error, and the code raises `ValueError`.
- A negative toll is an error in the base problem, and so is a value that is not an integer.
- Two roads may join the same pair of junctions, in the same or opposite directions. Each move uses whichever one is cheapest.
- A road from a junction to itself is allowed and never helps.
- A toll of `0` is allowed, so going against that road is free.
- When `s` equals `t`, the answer is `0`, even if no road exists.
- The code accepts `m = 0`, although the assumed limits start at `m = 1`.
- When several trips tie for the smallest toll, any one of them is a valid trip to return.
- The text input holds only unsigned ASCII digits and whitespace. Line breaks are treated like spaces. Missing or extra numbers are an error.
