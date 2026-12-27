# g042: Interval conflict check for one target interval

**Metadata:** kind coding, topic heaps, top-k, intervals and sweep line, roles SWE, level full-time (level not stated), round tech phone screen, reported Aug 2026 (window Jul to Sep 2026), mentions 1. Source: a reported Google interview (Aug 2026).

## Problem

You are given one target interval and a list of n existing intervals. Every interval is half-open, written [a, b), so it contains a and does not contain b. Decide whether the target overlaps at least one existing interval.

Two intervals that only share an endpoint do not overlap. For example, [1, 3) and [3, 5) touch at 3 and do not conflict. Two intervals [a, b) and [c, d) overlap exactly when a < d and c < b.

The existing intervals arrive in no particular order, and they may overlap each other. Return true when the target conflicts with any of them, and return false otherwise.

**Input format:** The practice version reads a line "start end", then a line with n, then n lines "si ei".

**Constraints:** 0 <= n <= 2 * 10^5. 0 <= start < end <= 10^9. 0 <= si < ei <= 10^9.

## Examples

| Target | Existing intervals | Answer |
|---|---|---|
| [3, 5) | [1, 3), [5, 7), [8, 10) | false |
| [3, 6) | [1, 4), [6, 8), [9, 10) | true |
| [4, 8) | [1, 4), [8, 12) | false |

In the first example the target touches [1, 3) at 3 and touches [5, 7) at 5, so neither touch counts. In the second example [3, 6) shares the stretch [3, 4) with [1, 4). In the third example both neighbors only touch the target.

**Report note:** The reporter expected a hard problem and blanked on this easy one. They sorted the list and wrote a tangled multi-case check, and the interviewer extended the call by ten minutes. The lesson is to keep an easy problem simple.

## Variants

1. **Return the conflicts:** Return every existing interval that overlaps the target, or return only the first one found.
2. **Closed intervals:** Treat intervals as [a, b] so that a shared endpoint counts as a conflict.
3. **Many queries:** The existing list is fixed and you must answer q target queries quickly.
4. **Calendar booking:** Intervals arrive one at a time. Accept and store each one only when it does not conflict with any interval already stored, and report whether it was accepted.

## Follow-ups

1. Why does the solution not need sorting?
2. How would you handle q queries against the same list of size n?
3. What changes when touching endpoints must count as a conflict?
4. How would you support inserts mixed with queries?
5. What happens when the list is too large for one machine, or arrives as a stream?

## Assumptions

- **Empty list:** When n = 0, the answer is false.
- **Valid intervals:** Every interval satisfies start < end, as the constraints promise. The code still treats an empty or reversed interval as holding no point, so such an interval never conflicts.
- **Integers:** Endpoints are integers up to 10^9. Python integers have no overflow, and the comparisons work equally for floats.
- **Duplicates:** The list may contain duplicate or nested intervals. They do not change the answer.
- **Output:** The function returns a Python bool. The I/O wrapper prints "true" or "false" in lower case.
- **Extra examples:** The source may list more examples after the third. Only the three above are known, so the bank uses those three.
