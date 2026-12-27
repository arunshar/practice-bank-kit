# a053: Largest k with at least k instances rated k or higher

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** Software Engineer (SDE intern) | **Level:** intern | **Round:** online assessment, first of two problems | **Reported months:** Sep 2026, Oct 2026 | **Difficulty:** easy | **Mentions:** 1

**Source:** a reported Amazon interview (Sep 2026, Oct 2026). The question page was available, but it holds only a one-sentence task and short notes. It has no examples, no numeric limits and no function signature.

## Problem

A service runs on many instances, and each instance has a rating. You get all the ratings in one array.

Call a number `k` supported when `k` or more of the instances have a rating of `k` or higher. Return the largest supported `k`.

Write `largest_threshold(ratings)`. The function name is the bank's.

The second problem in the same assessment was about splitting packages. The source gives no other detail about it.

## Examples

The source shows no examples. All of these are mine.

| Input | Output | Reason |
|---|---|---|
| `[4, 2, 7, 1, 4]` | 3 | Three ratings (4, 7, 4) are at least 3, and only three are at least 4. |
| `[3, 3, 3, 3, 1]` | 3 | Four ratings are at least 3, and none is at least 4. |
| `[9, 8, 10]` | 3 | All three ratings are at least 3. The answer does not have to appear in the array. |
| `[0, 0, 0]` | 0 | No rating reaches 1. |
| `[5]` | 1 | One rating is at least 1, and there is no second instance. |

## Constraints

The source gives no limits. These limits are mine.

- $0 \le n \le 10^5$, where $n$ is the number of instances.
- Each rating is an integer from 0 to $10^9$, so a rating can be larger than $n$.

## Variants

1. **Faster version:** Solve the base problem in $O(n)$ time in the worst case, even when ratings are as large as $10^9$. The source's preparation notes suggest this version. The bank's name is `largest_threshold_fast(ratings)`.
2. **Ratings already in order:** The array is sorted from lowest to highest. Find the answer without reading every rating. This variant is mine. The bank's name is `largest_threshold_sorted(ratings)`.

## Follow-ups

The source lists no follow-ups. All of these are mine.

1. **Live ratings:** Instances join and leave while the service runs. Keep the answer current after each change. The bank's name is `LiveThreshold()` with `add(rating)`, `remove(rating)` and `threshold()`.
2. **Many machines:** The ratings are spread over many machines. How do you find the answer without moving every rating to one place?
3. **Very little memory:** You can read the array as many times as you like, but you cannot change it, and you can store only a few numbers. What do you do?
4. **Small rating scale:** Ratings are whole stars from 1 to 5, and there are a million instances. What changes?
5. **Decimal ratings:** Ratings can be values such as 4.5, and `k` is still a whole number. What changes?

## Assumptions

- **No supported positive number:** The answer is 0, because zero or more instances always have a rating of 0 or higher. The source says to clarify this case, and its own hint also returns 0.
- **Empty array:** The answer is 0.
- **Zero ratings:** A rating of 0 is valid. The source leaves this open.
- **Ratings above the number of instances:** They are valid. The answer still cannot be larger than the number of instances.
- **Touching rule:** Both comparisons include equality. A rating of exactly `k` counts, and exactly `k` such instances are enough.
- **Duplicates:** Each instance counts separately, even when ratings are equal.
- **The answer itself:** `k` is a whole number, and it does not have to be one of the ratings.
- **Invalid ratings:** A negative rating, a value that is not an int, or a bool raises `ValueError`. The sorted version checks only the ratings that it reads.
- **Order in the sorted version:** The caller promises the order, and the function does not check it.
- **Input array:** No function changes the array that it receives.
- **Live version:** The threshold starts at 0. Removing a rating that is not present raises `ValueError` and changes nothing.
