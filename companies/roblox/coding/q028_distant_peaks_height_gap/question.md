# q028: Smallest height difference between two distant peaks

**Kind:** coding | **Topic:** binary search on index and on answer | **Roles:** SWE | **Level:** not reported | **Round:** not reported | **Reported month:** not reported | **Mentions:** 1 (single report) | **Difficulty:** medium

**Source:** a reported Roblox interview. Only a title and a one-line summary were available. The signature, the examples, the limits and the edge rules below are reconstructed for this bank. The source also gives a technique hint and tags, and `solution.md` states them.

## Problem

You receive two inputs:

- `heights` is a list of integers. `heights[i]` is the height of the peak at position `i`.
- `d` is a positive integer, the smallest allowed distance between the two peaks that you choose.

Choose two peaks at positions `i` and `j` with `|i - j| >= d`. Make the height difference `|heights[i] - heights[j]|` as small as you can.

Write `min_distant_peak_gap(heights, d)`, which returns that smallest difference. Return `None` when no two peaks are far enough apart.

## Examples

The source gives no examples. All of these are mine:

```text
heights = [4, 9, 1, 7, 3, 8], d = 2 -> 1
heights = [4, 9, 1, 7, 3, 8], d = 5 -> 4
heights = [4, 9, 1, 7, 3, 8], d = 6 -> None
heights = [10, 12, 15],       d = 1 -> 2
heights = [10, 12, 15],       d = 2 -> 5
```

In the first example, the peaks at positions 0 and 4 have heights 4 and 3. They are 4 positions apart, so the pair is allowed. In the second example, only positions 0 and 5 are far enough apart.

## Constraints

The source gives no limits. These are assumed for practice:

- The list holds between 0 and $10^5$ heights.
- Each height is between $-10^9$ and $10^9$, and heights may repeat.
- $d \ge 1$, and `d` may be larger than the list.

## Variants

The source reports no variants. All four are mine.

1. **Return the pair:** Implement `closest_distant_pair(heights, d)`, which returns the positions `(i, j)` with `i < j` that reach the smallest difference. When several pairs tie, return the one with the smallest `i`, and then the smallest `j`. Return `None` when no pair is allowed.
2. **Only true peaks count:** Implement `min_distant_local_peak_gap(heights, d)`. A position now counts as a peak only when both neighbors exist and are strictly lower. For `[1, 5, 2, 6, 3, 9, 0]` the peaks are at positions 1, 3 and 5. The answer is 1 for `d = 2` and 4 for `d = 3`.
3. **Uneven spacing:** Implement `min_gap_by_position(positions, heights, d)`. Peak `i` stands at the integer coordinate `positions[i]`, and the coordinates arrive in any order. For positions `[0, 10, 3, 25]` and heights `[5, 6, 50, 9]`, the answer is 1 for `d = 10` and 3 for `d = 12`.
4. **Heights arrive one at a time:** Implement `DistantPeakStream(d)` with a method `add(height)`. Each call appends one peak and returns the smallest allowed difference so far, or `None`. With `d = 2`, adding 4, 9, 1, 7, 3, 8 returns `None, None, 3, 2, 1, 1`.

## Follow-ups

The source reports no follow-ups. All of these are mine.

1. What is the simplest solution when `d = 1`?
2. The same list receives many queries with different values of `d`. What can you reuse?
3. The heights are integers in a small range of size $R$. Can you go faster?
4. The rule flips, and the two peaks must be at most `d` apart. What changes?
5. In the stream version, what does each call really cost in Python?
6. The list is too large for memory. What would you do?

## Assumptions

- Every element counts as a peak in the base problem. The summary does not say whether only local maxima count, so variant 2 covers that reading.
- Distance means the difference between positions, and a distance of exactly `d` is allowed.
- The two peaks are different elements, so `d` must be at least 1. A value of 0 or below raises `ValueError`.
- Equal heights at allowed positions give the answer 0. This is why "no pair" returns `None` and not 0.
- An empty list and a list of one peak return `None`.
- In variant 2, the first and last positions are never peaks. A flat top such as `[1, 5, 5, 1]` holds no peak, because neither 5 is strictly higher than both neighbors. Distance still counts positions in the original list.
- In variant 3, two peaks may share a coordinate. Their distance is 0, so they are not an allowed pair. Lists of different lengths raise `ValueError`.
- `d`, every height and every coordinate must be an `int`, and booleans are rejected. A wrong value raises `ValueError`. A rejected `add` call leaves the stream unchanged.
- The functions do not change their input lists.
