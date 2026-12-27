# g058: Pack servers into the fewest racks under bandwidth and power limits

**Metadata:** kind coding, topic backtracking and recursion, roles SWE, level L5, round onsite coding, reported Jul to Sep 2026, mentions 1. Source: a reported Google interview (Jul to Sep 2026, exact month not given).

## Problem

A data center has n servers to install. Server i draws bw[i] units of network bandwidth and power[i] units of electrical power. Every rack is identical, and a rack can carry at most B units of bandwidth and at most P units of power in total.

You must put each server into exactly one rack. In every rack, the bandwidth of its servers must add up to at most B, and their power must add up to at most P. Return the smallest number of racks that makes this possible. If any single server is too large for an empty rack, return -1.

**Input format:** The first line holds "n B P". Each of the next n lines holds "bw[i] power[i]". The output is one integer.

**Constraints:** 1 <= n <= 20, 1 <= B, P <= 10^9, and 1 <= bw[i], power[i] <= 10^9.

## Examples

| n | B | P | servers (bw, power) | answer | note |
|---|---|---|---|---|---|
| 4 | 10 | 10 | (6,4), (4,6), (5,5), (5,5) | 2 | The first two servers share one rack, and the last two share another. |
| 3 | 10 | 10 | (6,6), (5,5), (4,4) | 2 | Server (6,6) pairs with (4,4), and (5,5) sits alone. |
| 2 | 10 | 10 | (11,1), (1,1) | -1 | The first server exceeds the bandwidth cap even in an empty rack. |

## Variants

1. **Return the assignment:** Output the actual grouping of servers into racks, along with the count.
2. **One resource only:** Drop the power limit. This is classic one-dimensional bin packing.
3. **More resources:** Each server also needs CPU, memory, rack units, and so on, so demands become d-dimensional vectors.
4. **Large n:** n grows to hundreds or thousands, so exact exponential search no longer fits the time limit.

## Follow-ups

1. Why does the 1D trick of storing (racks used, load of the current rack) per mask fail once there are two resources?
2. Can you prune the search with a lower bound, and what is a good one?
3. How would you handle racks of several types with different capacities and costs?
4. Servers arrive one at a time and must be placed right away. What online strategy would you use, and how good is it?
5. How would you check your solution for correctness when the interviewer gives no counterexample?

## Assumptions

- **Assumptions:** These choices resolve the open points in the report.
- n = 0 returns 0 racks. The stated range starts at 1, but the empty case should not crash.
- A load exactly equal to B or P is allowed, because the limits are "at most".
- The -1 check is per server. When every server fits alone, an answer always exists, since n racks with one server each is valid.
- All values are positive integers, so sums never need floating point. Python integers do not overflow, and in C++ the sums need 64-bit integers.
- Racks are identical, so two packings that differ only by relabeling racks count as the same.
- The base answer is just the count. The assignment is the first variant.
