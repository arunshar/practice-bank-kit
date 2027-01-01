# p126: Slowest eating speed that finishes every banana pile in time

**Kind:** coding | **Topic:** binary search on index and on answer | **Roles:** SWE | **Level:** not stated | **Round:** phone screen | **Difficulty:** medium | **Reported:** Apr 2026 | **Mentions:** 1 (the page calls it a single report)

**Source:** a reported Apple interview (Apr 2026). The full question page was read. It gives the rules, three examples and the limits. The answer starts from the doordash bank (d017), which asks the same question about orders and a deadline.

## Problem

Koko has several piles of bananas, and `piles[i]` is the number of bananas in pile `i`. The guards come back in `h` hours, and she wants to finish every pile before then.

She picks one whole-number speed `k`, in bananas per hour, and keeps it. In each hour she chooses one pile and eats `k` bananas from it. If the pile holds fewer than `k` bananas, she eats what is left and then eats nothing else in that hour.

Find the smallest whole-number speed `k` that lets her eat everything within `h` hours.

Write `min_eating_speed(piles, h)`.

## Examples

The first three examples come from the source.

| piles | h | result | reason |
|---|---|---|---|
| `[3, 6, 7, 11]` | 8 | 4 | Speed 4 takes 1 + 2 + 2 + 3 = 8 hours. |
| `[30, 11, 23, 4, 20]` | 5 | 30 | There are 5 piles and 5 hours, so each pile must be done in one hour. |
| `[30, 11, 23, 4, 20]` | 6 | 23 | Speed 23 takes 2 + 1 + 1 + 1 + 1 = 6 hours. |

These are mine.

| piles | h | result | reason |
|---|---|---|---|
| `[10]` | 4 | 3 | Speed 3 takes 4 hours, and speed 2 takes 5 hours. |
| `[4, 4]` | 100 | 1 | There is plenty of time, and 1 is the smallest speed allowed. |
| `[6, 2, 5]` | 2 | `None` | Three piles need at least three hours. The source rules this input out. |

## Constraints

These limits come from the source.

- There are 1 to $10^4$ piles.
- `h` is at least the number of piles and at most $10^9$.
- Each pile holds 1 to $10^9$ bananas.

## Variants

The source states no variants. These are the bank's own.

1. **No lost time:** Koko may start the next pile in the middle of an hour. Write `min_speed_without_loss(piles, h)`. For `[1, 1, 10]` and 4 hours the result is 3, while the base problem gives 5.
2. **Several eaters:** There are `eaters` eaters with the same speed. In each hour every eater picks one pile, and any number of them may share a pile. Write `min_speed_shared(piles, h, eaters)`. For `[10]`, 2 hours and 2 eaters the result is 3.
3. **A deadline for each pile:** Each pile goes bad at its own time. Write `min_speed_with_deadlines(piles)` for one eater and a list of `(size, deadline)` pairs. For `[(4, 1), (6, 4)]` the result is 4, while one shared deadline of 4 hours gives 3.

## Follow-ups

The source states no follow-ups. These are mine.

1. Why is the largest pile a good enough upper limit for `k`? Why do you not need the total?
2. How do you round a division up safely with whole numbers only?
3. Does the order in which she eats the piles matter?
4. In variant 2, what changes if only one eater may eat from a pile in any hour? What if each pile belongs to one eater from start to finish?
5. What if the speed may be a fraction?
6. The same code must run in Java or C++ with fixed-size integers. What can go wrong?

## Assumptions

1. **Too few hours:** The result is `None` when no speed can work. The source promises that `h` is at least the number of piles, so its inputs never reach this case.
2. **Smallest speed:** `k` is at least 1. An empty list gives 1, because every speed works.
3. **Deadline:** It is inclusive, so finishing exactly at the end of the last hour is in time.
4. **Bad values:** A pile, `h`, `eaters` or a deadline that is below 1 or is not a whole number raises `ValueError`. Booleans and floats count as bad values.
5. **Upper limits:** The code does not enforce the upper limits above, and larger integers also work.
6. **Exact finish:** A pile that ends exactly at the end of an hour loses nothing, and the next pile starts in the next hour.
7. **Own deadlines:** Each deadline counts hours from the start and is inclusive. Koko chooses the order of the piles. The result is `None` when no speed works.
