# a068: Two Sum and the two-movie flight variant

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** Software Engineer | **Level:** new grad for the phone report, and the flight version gives no level | **Round:** phone interview for the base problem, and the flight version gives only a 25-minute time estimate | **Reported month:** Aug 2026 for the phone report, and none is given for the flight version | **Difficulty:** easy on the flight version, and untagged on the phone report | **Mentions:** 1 (a lower bound, because the two versions may come from different interviews)

**Source:** a reported Amazon interview (Aug 2026). A full question page was available for the base problem. Only a one-line summary was available for the flight version.

## Problem

**Part 1, the base problem:** You get a list of integers `nums` and an integer `target`. Two different positions in the list hold values that add up to `target`, and only one such pair of positions exists. Return those two positions, counted from 0. You may not pair a position with itself, and the order of the two positions does not matter.

Write `two_sum(nums, target)`.

The source also gives a text format. The first line holds the length `n`, the second line holds the `n` integers, and the third line holds `target`. Print the two positions with one space between them. The bank's name for this wrapper is `two_sum_text(text)`.

**Part 2, the flight version:** A flight lasts 12 hours. Given a list of movies with their runtimes, recommend two different movies that together fill the flight exactly.

Write `recommend_movies(movies, flight_minutes=720)`, where each movie is a pair `(title, minutes)`. Return the two titles, or `None` when no two movies fit.

In the phone report, this problem shared one call with three behavioral questions, two questions about generative AI, a bracket-matching problem and a further Two Sum variation. I suggest about 10 minutes for Part 1.

## Examples

This example comes from the source.

| Input text | Output |
|---|---|
| `4` / `2 7 11 15` / `9` (three lines) | `0 1` |

These examples are mine.

| Call | Result |
|---|---|
| `two_sum([3, 3], 6)` | `(0, 1)` |
| `two_sum([3, 2, 4], 6)` | `(1, 2)` |
| `two_sum([-5, 8, 0, 5, 1], 0)` | `(0, 3)` |
| `recommend_movies([("A", 300), ("B", 360), ("C", 420)])` | `("A", "C")` |
| `recommend_movies([("A", 360), ("B", 200)])` | `None` |

## Constraints

These limits come from the source and apply to Part 1.

- $2 \le n \le 10^5$.
- $-10^9 \le$ `nums[i]` $\le 10^9$, and `target` has the same limits.
- Exactly one valid pair exists.

The source gives no limits for the flight version.

## Variants

The phone report says that the candidate also got a variation of Two Sum, but it does not describe the variation. The four variants below are my own choice of likely ones.

1. **Sorted input:** The list is already in ascending order, and you may use only a constant amount of extra memory. The bank's name is `two_sum_sorted(nums, target)`.
2. **Count the pairs:** Any number of pairs may exist. Return how many pairs of positions `i < j` add up to `target`. The bank's name is `count_pairs(nums, target)`.
3. **List the distinct pairs:** Return each pair of values that adds up to `target` once, however often the values repeat. The bank's name is `distinct_value_pairs(nums, target)`.
4. **Fill the flight as well as possible:** No exact fit is needed now. Choose two movies whose total runtime is as large as possible without going over `limit`. The bank's name is `longest_pair_within(runtimes, limit)`, and it returns two positions or `None`.

## Follow-ups

The source shows no follow-ups. These are mine.

1. **Live data:** Values arrive one at a time, and a caller may ask at any moment whether two of the values seen so far add up to some target. The bank's name is `PairStore` with `add(value)` and `has_pair(target)`.
2. **Less memory:** The list is unsorted and you cannot afford extra memory that grows with it. What do you do, and what do you lose?
3. **Three movies:** The passenger wants exactly three movies that fill the flight. How does the cost change?
4. **Too big for one machine:** The list is spread over many machines. How do you find the pair?

## Assumptions

- **Output order:** `two_sum` returns the smaller position first. The source accepts either order.
- **No valid pair:** `two_sum`, `two_sum_text` and `two_sum_sorted` raise `ValueError`, because the source promises that a pair exists. The movie functions return `None`, because a passenger's list may have no fit.
- **Several valid pairs:** The source rules this out for Part 1. If it happens in `two_sum` or `recommend_movies`, the pair whose later item comes first in the list wins. If that still leaves a tie, the earlier partner wins. `two_sum_sorted` may return any valid pair.
- **Titles or positions:** The source does not say what the flight version returns, so I chose titles. They come back in list order. Two different entries may share a title and still form a pair.
- **Units:** Runtimes are whole minutes, so 12 hours is 720. A runtime, `flight_minutes` or `limit` that is not a positive integer raises `ValueError`. A bool is also rejected.
- **Exact fit:** Part 2 needs the total to equal the flight length. There is no gap between the movies.
- **Touching the limit:** In `longest_pair_within`, a total equal to `limit` is allowed.
- **Ties in `longest_pair_within`:** When totals tie, the pair that holds the longest single movie wins. When runtimes repeat, the earliest positions with those runtimes win. The smaller position is returned first.
- **Unsorted input:** `two_sum_sorted` raises `ValueError` when the list is not in ascending order. Equal neighbors are fine.
- **Distinct pairs:** Each pair is written `(smaller, larger)`, and the list is in ascending order. A pair of equal values needs that value at two positions.
- **Text input:** Any whitespace may separate the numbers. A length below 2, a wrong number of values, or a token that is not an ASCII decimal integer raises `ValueError`. A leading `+` or `-` is allowed. The upper limits on `n` and on the values are not enforced.
- **Live data:** Equal values that were added twice count as two items. A store with fewer than two values has no pair.
