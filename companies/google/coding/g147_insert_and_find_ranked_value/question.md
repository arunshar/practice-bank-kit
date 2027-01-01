# g147: Class that inserts numbers and returns the value at any rank from the top

**Metadata:** kind coding, topic trees, tries and linked lists, roles SWE, level not stated, round onsite coding round 1 (45 minutes), difficulty medium, frequency single report, last asked 4 Feb 2026, mentions 1.

**Source:** a reported Google interview (Feb 2026).

## Problem

Design a class that stores integers and supports two operations:

- `insert(num)` adds the integer `num`. The same number can be added many times, and every copy is kept.
- `findLargest(k)` returns the element at index `k` when all stored values are written from largest to smallest. Copies stay in that list, so they take separate places. The index starts at 0.

So `findLargest(0)` is the maximum. `findLargest(1)` is the next value in the list, and it equals the maximum when the maximum was inserted twice. The rank `k` can be different in every call.

The two operations can come in any order. The interviewer wants `findLargest` to be as fast as possible. The cost of `insert` matters less.

Write the class `LargestFinder`.

## Examples

Example 1 comes from the source. Example 2 is mine.

**Example 1:**

| Call | Result |
|---|---|
| `insert(3)`, `insert(3)`, `insert(2)` | |
| `findLargest(0)` | 3 |
| `findLargest(1)` | 3 |
| `findLargest(2)` | 2 |

**Example 2:**

| Call | Result |
|---|---|
| `insert(5)` | |
| `findLargest(0)` | 5 |
| `insert(8)` | |
| `findLargest(0)` | 8 |
| `findLargest(1)` | 5 |
| `findLargest(2)` | raises `IndexError` |

## Constraints

The source gives no limits on the values or on the number of calls. Ask for both, because they decide the design.

## Variants

The source compares several designs for other workloads. I turned three of those cases into classes, and the exact interfaces are mine.

1. **Both operations are frequent:** Neither operation may take time proportional to the number of stored values. Write `FastInsertFinder` with the same two methods. Add `remove(num)`, which removes one copy. It returns `True`, or `False` when there is no copy.
2. **The values lie in a known small range:** Write `SmallRangeFinder(low, high)` with the same two methods. Both ends of the range are allowed. `insert` raises `ValueError` outside the range, and the constructor raises it when `low > high`.
3. **The rank never changes:** Write `FixedRankFinder(k)` with `insert(num)` and `findLargest()`. The constructor raises `ValueError` when `k` is negative. `findLargest` raises `IndexError` while there are fewer than `k + 1` values.

## Follow-ups

The first two come from the source. The others are mine.

1. Defend your data structure. What would make you choose another one?
2. Why does the usual design for a running median not solve this problem?
3. Inserts arrive in large bursts, and queries come only between the bursts. What changes?
4. Equal values should now share one rank. What changes?
5. The values are spread over many machines. How do you find the value at rank `k`?

## Assumptions

- **Bad rank:** The source does not say what to do when there is no value at rank `k`. The code raises `IndexError` unless `0 <= k <` the number of stored values. An empty collection therefore raises it for every `k`.
- **Types:** `num` and `k` are integers, and `num` can be negative. The code does not check their types.
- **Single thread:** Calls do not run at the same time.
