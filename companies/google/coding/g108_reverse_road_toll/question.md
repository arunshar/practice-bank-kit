# g108: Minimum total toll when driving against one-way roads

**Metadata:** kind coding, topic shortest paths and grid search, roles software engineer, level not stated, round technical phone screen, reported Nov 2026, mentions 1.

**Source:** a reported Google interview (Nov 2026).

## Problem

A map has `n` junctions and `m` one-way roads. Each road is a triple `(u, v, c)`: it points from `u` to `v` and carries a toll `c` that is zero or more.

You may drive a road in either direction. Driving from `u` to `v` follows the road and costs nothing. Driving from `v` to `u` goes against the road and costs `c`. You pay the toll each time you go against a road.

Given a start junction `s` and a target junction `t`, find the smallest total toll for a trip from `s` to `t`. Return `0` when `s` equals `t`. Return `-1` when no trip reaches `t`.

**Input format:** The first line holds `n m`. Each of the next `m` lines holds `u v c`. The last line holds `s t`.

**Output:** one integer.

The reported page presents this as an extension of an earlier problem. That earlier problem was not shown. It may be variant 1 below, but no page confirms this.

## Examples

The first example comes from the source. The other two were written for this bank.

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

**Example 2 (added for practice):**

```
3 1
0 1 4
0 2
```

Output: `-1`. No road touches junction 2.

**Example 3 (added for practice):**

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

The first variant is reported separately, as a single report with no month or round. It expects 0-1 BFS and also accepts Dijkstra. The source shows no other variants, and the other two were written for practice.

1. **Count the wrong-way moves (reported):** The roads have no tolls. Find the fewest moves against a road on a trip from `s` to `t`, or `-1`.
2. **Return the trip (added for practice):** Return the smallest total toll and one list of junctions that achieves it.
3. **Read the text format (added for practice):** Take the whole input as one string in the format above and return the answer.

## Follow-ups

The source shows no follow-ups. These were written for practice.

1. Why is it not enough to count the number of roads on the trip?
2. How large can the answer be, and what does that mean in C++ or Java?
3. What changes if a toll can be negative?
4. The start stays the same and there are many targets. What do you do?
5. What changes if following a road also has a cost?
6. Many roads can be driven for free in a loop. Can you use that to shrink the map?

## Assumptions

Each item is a choice made for this bank where the source is silent or unconfirmed.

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
