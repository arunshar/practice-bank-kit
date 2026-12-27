# i016: Minimize the longest hiking stretch with exactly k rest stops

**Kind:** coding | **Topic:** binary search on index and on answer | **Roles:** Software Engineer (SWE) | **Level:** not tagged | **Round:** onsite coding 1 | **Reported month:** Aug 2026 | **Difficulty:** not tagged | **Mentions:** 1

**Source:** a reported Pinterest interview (Aug 2026). The candidate's own report is only a short summary: there are K rest stops, all of them must be used, and the longest unbroken climbing time must be as short as possible. The full task, limits and two examples below come from the problem card on the same page, so the interviewer's exact words are not known.

## Problem

A trail is made of `n` segments that you walk in a fixed order. The list `times` gives the walking time of each segment as a positive integer.

You must place exactly `k` rest stops. A stop goes between two neighboring segments, and one gap holds at most one stop. The stops cut the trail into `k + 1` stretches, and every stretch contains at least one segment. The length of a stretch is the sum of its segment times.

Write `minimize_longest_hike(times, k)`. It returns the smallest value that the longest stretch can have when the stops are placed as well as possible.

The problem card uses text input. The first line holds `n` and `k`, and the second line holds the `n` times. The output is one integer. Write `solve_text(text)` for this format, and return the answer as a string.

## Examples

The first two rows come from the source, and the others are mine.

| `times` | `k` | Result | Reason |
|---|---|---|---|
| `[7, 2, 5, 10, 8]` | `2` | `14` | The stretches `[7, 2, 5]`, `[10]` and `[8]` take 14, 10 and 8. |
| `[1, 2, 3, 4]` | `1` | `6` | The stop goes between 3 and 4, so both sides are `[1, 2, 3]` and `[4]`. |
| `[4, 9, 3]` | `0` | `16` | There is no stop, so the whole trail is one stretch. |
| `[4, 9, 3]` | `2` | `9` | Every segment is its own stretch. |
| `[1, 1, 1, 9]` | `2` | `9` | The last segment takes 9 wherever the stops go. |

The first example as text is `"5 2\n7 2 5 10 8"`, and the output is `"14"`.

## Constraints

- `1 <= n <= 100,000`
- `0 <= k < n`, so exactly `k` stops can be placed.
- `1 <= times[i] <= 1,000,000,000`

## Variants

The source lists no variants, so these three are mine.

1. **Return the stops:** Write `place_rest_stops(times, k)`, which returns the positions of the `k` stops in one best plan. Position `i` means that the stop is just before `times[i]`, so positions run from `1` to `n - 1`. For `[7, 2, 5, 10, 8]` and `k = 2` it returns `[3, 4]`.
2. **At most k stops:** Write `minimize_longest_hike_up_to(times, k)`. You may leave stops unused, and `k` may be `n` or larger. For `[4, 9, 3]` and `k = 50` it returns `9`.
3. **Zero and negative values:** Write `minimize_largest_sum_any_sign(values, k)`. It has the same exact rule of `k` cuts, but the values may be any integers, such as height gained and lost. Here `n` is at most 200. For `[5, -4]` it returns `1` with `k = 0` and `5` with `k = 1`.

## Follow-ups

The source records no follow-ups, so these are mine. Number 2 is based on what the candidate reports having tried.

1. Why does your method find the smallest value, and how does it respect the word "exactly"?
2. A candidate starts with recursion plus memoization. How slow is that at the stated limits?
3. What can go wrong with number sizes in Java or C++?
4. One trail gets many queries with different small values of `k`. What do you prepare in advance?
5. Stops are allowed only at some of the gaps. What changes?
6. The times are decimal numbers. What changes?
7. Now make the shortest stretch as long as possible. What changes?

## Assumptions

1. A stretch is never empty, two stops never share a gap, and no stop goes before the first or after the last segment.
2. A stretch whose time equals a limit is within that limit. Only a larger time breaks it.
3. The segment order is fixed, and a segment cannot be split.
4. When several plans are equally good, `place_rest_stops` may return any of them. The positions must be in increasing order, and there must be exactly `k` of them.
5. The functions raise `ValueError` for an empty list, for a value that is not an integer, for a time below 1 and for a negative `k`. `True` and `False` do not count as integers.
6. The exact versions also raise `ValueError` when `k >= n`. `minimize_longest_hike_up_to` accepts that case, because spare stops may stay unused.
7. `solve_text` accepts any whitespace between numbers. It raises `ValueError` when a token has anything but the ten ASCII digits, or when the number of times differs from `n`.
8. The functions do not change their input.
