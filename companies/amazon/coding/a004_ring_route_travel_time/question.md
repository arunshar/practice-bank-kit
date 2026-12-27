# a004: Total travel time around a ring of stops

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** untagged, with one SDE II report | **Round:** online assessment, 40 minutes | **Reported month:** Aug 2026 and Sep 2026 | **Mentions:** 7 | **Difficulty:** medium (the query variant is tagged easy)

**Source:** a reported Amazon interview (Sep 2026). The main version had a full requirements page. The clockwise report and the query variant had only short summaries.

## Problem

A delivery network has `m` hubs placed on a ring. They are numbered 1 to `m` in clockwise order, and hub `m` is joined back to hub 1.

You receive two lists:

- `transition_times` holds the travel time of each edge between neighboring hubs. Entry `i` (counting from 0) joins hub `i + 1` to the next hub clockwise. The last entry joins hub `m` to hub 1.
- `requested_hubs` holds the hubs that a drone must visit, in the order in which it must visit them.

The drone starts at hub 1. On each leg it may fly clockwise or counter-clockwise, and it takes the cheaper direction. Return the smallest total travel time that completes every visit in the given order.

## Examples

The source shows no examples. All of these are mine.

| # | transition_times | requested_hubs | Answer | Leg costs |
|---|---|---|---|---|
| 1 | `[3, 2, 4, 6]` | `[3, 4, 2]` | 15 | 5, 4, 6 |
| 2 | `[3, 2, 4, 6]` | `[4, 1]` | 12 | 6, 6 |
| 3 | `[3, 2, 4, 6]` | `[3, 3]` | 5 | 5, 0 |
| 4 | `[5, 2]` | `[2, 1]` | 4 | 2, 2 |
| 5 | `[3, 2, 4, 6]` | `[]` | 0 | none |

In example 1, the leg from hub 4 to hub 2 costs 9 clockwise (6 + 3) and 6 counter-clockwise (4 + 2), so the drone pays 6.

## Constraints

The source gives no numeric limits. These limits are mine:

- The ring has 2 to 100,000 hubs.
- The route has 0 to 100,000 requested hubs, and each one is an integer from 1 to `m`.
- Each transition time is an integer from 0 to 1,000,000,000. Times can differ from edge to edge.

## Variants

1. **Clockwise only:** One SDE II online assessment lets the drone fly only clockwise. Return the total time for the same start and the same ordered list. A repeated destination costs zero. With `[3, 2, 4, 6]` and `[3, 4, 2]` the answer is 18, from legs 5, 4 and 9. (This example is mine.)
2. **Stream of pairs:** Stops form a ring, and a stream of `(a, b)` pairs arrives. Each pair is an independent question about the cheaper distance from stop `a` to stop `b`. Return the accumulated total over all pairs. With `[3, 2, 4, 6]` and pairs `(1, 3)`, `(4, 2)`, `(2, 2)` the answer is 11. (This example is mine.)

## Follow-ups

The source shows no follow-ups. These practice follow-ups are mine:

1. The drone must return to hub 1 after its last visit. What changes?
2. An edge costs a different amount in each direction, for example because of wind. What changes?
3. Edge times change while distance queries keep arriving. How do you support both?

## Assumptions

1. **Direction:** The base problem allows both directions, because the full page says so. The clockwise version is a separate function. Ask which one applies before coding.
2. **Edge times:** The source describes an entry as the cost of leaving a hub for its neighbor. I read this as one cost per edge that is the same in both directions.
3. **Two hubs:** A ring of two hubs has two separate parallel edges. Entry 0 is the clockwise edge from hub 1 to hub 2, and entry 1 is the clockwise edge from hub 2 to hub 1. The drone may use either one on any leg.
4. **Fewer than two hubs:** A list with zero or one transition time raises `ValueError`.
5. **Zero-length leg:** A leg from a hub to itself costs 0 in every version. The drone does not fly a full loop.
6. **Ties:** When both directions cost the same, the leg costs that shared value. Only the total is returned, so no direction is chosen.
7. **Empty input:** An empty route or an empty stream returns 0.
8. **End of route:** The drone stops at the last requested hub and does not return to hub 1.
9. **Service time:** Dropping a package takes no time.
10. **Invalid input:** A hub label outside 1 to `m`, a negative time, or a value that is not an integer (booleans included) raises `ValueError`.
11. **Hub count:** `m` is the length of `transition_times`, so it is not passed separately.
12. **Stream labels:** The pairs in variant 2 also use labels 1 to `m`.
