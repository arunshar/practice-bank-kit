# m060: Count distinct values in a sorted array

**Metadata:** kind coding | topic binary search on index and on answer | difficulty medium | roles SWE | level not stated | round onsite coding (second coding round) | reported Jul 2026 | mentions 1

**Source:** a reported Meta interview (Jul 2026). The report is dated July 2026, and that candidate's process ran from March to June 2026. Only a short summary was available. It has no formal statement, no examples and no size limits. A second page gives only the title and two keywords.

## Problem

You receive an array whose values are already sorted, and it may hold repeated values. Return $K$, the number of different values in the array.

Write `count_distinct(nums)` for this first version. Any correct answer that reads each value once is fine here.

Then assume that the array is very long and that $K$ is much smaller than its length $n$. Write `count_distinct_large(nums)`, which returns the same number and reads far fewer than $n$ positions in that case.

## Examples

The source gives no examples. All of these are mine.

| `nums` | Result | Reason |
|---|---|---|
| `[1, 1, 2, 2, 2, 5]` | 3 | The different values are 1, 2 and 5. |
| `[4, 4, 4, 4, 4]` | 1 | One value fills the array. |
| `[-3, -1, 0, 7]` | 4 | No value repeats. |
| `[1, 2, 2, 2, 2, 2, 3]` | 3 | The value 2 covers the middle of the array. |
| `[9]` | 1 | One element is one value. |
| `[]` | 0 | An empty array has no values. |

## Constraints

- The source states only that $K$ is much smaller than $n$ in the second part. The numbers below are my targets.
- For $n = 10^6$ and $K = 10$, `count_distinct_large` must read fewer than 1,000 positions.
- When $K$ is close to $n$, `count_distinct_large` must read at most $3n$ positions.
- `count_distinct_large` may use only `len(nums)` and single reads `nums[i]` with $0 \le i < n$. It must not copy or slice the array.

## Variants

1. **Few different values (source):** $K$ is much smaller than $n$. This is `count_distinct_large` above.
2. **A second method (mine):** Write `count_distinct_large_alt(nums)`. It has the same contract and the same read targets, but it must work in a different way from your first method.
3. **Values with their counts (mine):** Write `distinct_runs(nums)`, which returns a list of `(value, count)` pairs in array order. The read targets stay the same. For `[1, 1, 2, 2, 2, 5]` the result is `[(1, 2), (2, 3), (5, 1)]`.

## Follow-ups

These come from the source:

1. The first answer reads every element. How do you improve it when $K$ is much smaller than $n$?
2. The interviewer told the candidate that the faster code could count one value more than once. When could that happen, and how do you show that your code avoids it?

These are mine:

3. The array is stored as consecutive pieces, for example one piece per machine. Write `count_distinct_in_pieces(pieces)`, which returns the number of different values in the whole array. For `[[1, 2], [2, 2], [], [2, 3]]` the result is 3.
4. What happens to your running time when almost every value is different?
5. What changes when the array is not sorted?

## Assumptions

- **Order:** The caller promises that the array is sorted. Non-increasing order is accepted too, and it gives the same count. The functions do not check the promise, because the check alone would read the whole array. The result on unsorted input is not specified.
- **Equality:** Two values are the same when `==` says so. Values such as NaN, which do not equal themselves, are not allowed.
- **Empty input:** The count is 0, and `distinct_runs` returns an empty list. This is not an error.
- **K is unknown:** The caller does not pass $K$. The function must be correct for every $K$ from 0 to $n$.
- **Pieces:** Joining the pieces in the given order gives one sorted array. A piece may be empty. Equal values that touch across a piece border count once, even when the value covers several pieces or an empty piece lies between them.
- **Cost:** I count reads of array positions, because the array may be on slow storage.
- **Input:** No function changes its input.
