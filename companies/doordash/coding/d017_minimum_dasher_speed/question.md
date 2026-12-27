# d017: Slowest speed that still meets the deadline

**Kind:** coding. **Topic:** binary search on index and on answer. **Roles:** SWE. **Level:** untagged. **Round:** onsite coding, with no reported length. **Reported month:** Aug 2026. **Mentions:** 1.

**Source:** a reported DoorDash interview (Aug 2026). The source gives the rules and the follow-ups, but it shows no examples and no function signature. It rates the question medium.

## Problem

A dasher has a list of orders. Each order has a workload, which is a whole number of units. All the orders must be done within `hours` hours.

The dasher works at a fixed speed of `K` units per hour, and `K` is a whole number. In any one hour the dasher works on a single order. If that order is finished before the hour ends, the rest of the hour is lost and no other order can use it. An order that needs more than one hour simply continues in another hour.

Find the smallest `K` that finishes every order in time.

Write `minimum_speed(workloads, hours)`.

## Examples

The source shows no examples. All of these are mine.

| workloads | hours | result | reason |
|---|---|---|---|
| `[5, 9, 4, 12]` | 7 | 5 | Speed 5 takes 1 + 2 + 1 + 3 = 7 hours. Speed 4 takes 2 + 3 + 1 + 3 = 9 hours. |
| `[10]` | 4 | 3 | Speed 3 takes 4 hours, and speed 2 takes 5 hours. |
| `[8, 3, 8]` | 3 | 8 | Every order must be finished in one hour. |
| `[4, 4]` | 100 | 1 | There is plenty of time, and 1 is the smallest speed allowed. |
| `[6, 2, 5]` | 2 | `None` | Three orders need at least three separate hours. |

## Constraints

The source gives no limits. These are my working limits.

- There are 0 to 100,000 orders.
- Each workload is a whole number from 1 to $10^{18}$.
- `hours` is a whole number from 1 to $10^{18}$.

## Variants

The source names a version with several dashers, but it says that the round only discussed it and did not code it. It also does not say how dashers may share an order. Variants 2 to 5 are my concrete versions of it, and variant 1 is my own addition.

1. **No lost time:** The dasher can start the next order in the middle of an hour. Write `minimum_speed_without_loss(workloads, hours)`. For `[1, 1, 10]` and 4 hours the result is 3, while the base problem gives 5.
2. **Several dashers, free sharing:** There are `dashers` dashers with the same speed. Any number of them may work on the same order in the same hour. Write `minimum_speed_shared(workloads, hours, dashers)`. For `[10]`, 2 hours and 2 dashers the result is 3.
3. **Several dashers, handoff only:** An order may move from one dasher to another between hours, but only one dasher works on it in any hour. Write `minimum_speed_handoff(workloads, hours, dashers)`. For `[10]`, 2 hours and 2 dashers the result is 5.
4. **Several dashers, one owner:** Each order stays with one dasher from start to finish. You choose who gets which order. Write `minimum_speed_one_owner(workloads, hours, dashers)` for at most 12 orders. For `[4, 4, 4]`, 3 hours and 2 dashers the result is 4, while variants 2 and 3 give 2.
5. **Several dashers, one owner, fixed order:** The list is in priority order. Whenever a dasher is free, that dasher takes the next order in the list and keeps it until it is done. Write `minimum_speed_priority_list(workloads, hours, dashers)`. For `[1, 1, 2]`, 2 hours and 2 dashers the result is 2, while variant 4 gives 1.

## Follow-ups

The first four come from the source. The last two are mine.

1. Why is the largest single workload a good enough upper limit for `K`? Why do you not need the total workload?
2. How do you round a division up safely with whole numbers only?
3. The orders must now be done in a given priority order. Does the answer change?
4. How does the check for one speed change when `M` dashers share the orders?
5. Each order now has its own deadline. Write `minimum_speed_with_deadlines(orders)` for one dasher and a list of `(workload, deadline)` pairs. For `[(4, 1), (6, 4)]` the result is 4, while one shared deadline of 4 hours gives 3.
6. The same code must run in Java or C++ with fixed-size integers. What can go wrong?

## Assumptions

1. **Too few hours:** The result is `None` when no speed can work. For one dasher this means fewer hours than orders. The source says to confirm that this does not happen, and it gives no return value.
2. **Smallest speed:** `K` is at least 1. An empty list gives 1, because every speed works.
3. **Deadline:** It is inclusive, so finishing exactly at the end of the last hour is in time.
4. **Workloads:** A workload below 1 raises `ValueError`, because an empty order is not an order. A value that is not a whole number also raises it, and this includes booleans and floats.
5. **Hours and dashers:** Each must be a whole number of at least 1. Anything else raises `ValueError`.
6. **Exact finish:** An order that ends exactly at the end of an hour loses nothing, and the next order starts in the next hour.
7. **Order of work:** The base problem lets the dasher choose the order of work. All the orders are ready at the start.
8. **Several dashers:** They all have the same speed, and a handoff takes no time. The lost-hour rule holds for each dasher in variants 2 to 5.
9. **Size limit in variant 4:** More than `MAX_ONE_OWNER_ORDERS` orders raises `ValueError`.
10. **Own deadlines:** Each deadline counts hours from the start and is inclusive. An empty list gives 1, and an order set that no speed can finish gives `None`.
