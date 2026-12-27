# u017: Maximum jump score with steps of 1 or a prime ending in 3

**Metadata:** kind coding, topic dynamic programming on 1-D arrays and grids, roles SWE and SDE II, level SDE II where stated, round online assessment (one of 2 problems in 90 minutes), reported May and Jun 2026 (last asked 1 Jun 2026), mentions 1 in the May to Oct 2026 trend guide, reported difficulty hard.

**Source:** a reported Uber interview (Jun 2026). A second report (May 2026) names a jump game with prime step counts and gives no more detail.

## Problem

You get an integer array `arr` with `n` elements, and `arr[i]` is the score of index `i`. You start on index 0 and you must finish exactly on index `n - 1`.

Every move goes to the right and stays inside the array. The length of a move is either 1 or any prime number whose last digit is 3. The first such primes are 3, 13, 23, 43, 53, 73, 83 and 103. The numbers 33, 63 and 93 also end in 3, but they are not prime, so they are not legal.

Your total is the sum of `arr` over every index that you land on. The start and the end both count. Return the largest total that you can reach.

```python
def max_jump_score(arr: list[int]) -> int: ...
```

## Examples

The first three examples come from the source. The last two are ours.

| arr | answer | reason |
|---|---|---|
| `[5, -100, 4, 10]` | `15` | One move of length 3 skips the -100, and 5 + 10 = 15. |
| `[4, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, -1, 20]` | `24` | One move of length 13 goes straight to the end, and 4 + 20 = 24. |
| `[7]` | `7` | The start is already the last index. |
| `[1, -5, 2]` | `-2` | A move of length 2 is not legal, so you must land on the -5. |
| `[2, -9]` | `-7` | The answer can be negative. |

## Constraints

- `1 <= n <= 10^5`
- `-10^4 <= arr[i] <= 10^4`
- The report says that 2 or 3 small tests are visible. The hidden tests use `n` near `10^5`, and a simple quadratic solution times out on them.

## Variants

1. **Capped prime jumps, reachability only (V1):** You get an array `nums` of non-negative integers and you start on index 0. From index `i` you may jump right by `d` only when `d` is prime and `d <= nums[i]`. A step of 1 is not legal here, because 1 is not prime. Decide whether the last index can be reached. The input is `n` and then `n` integers, and the output is `true` or `false`. The limits are `1 <= n <= 2 * 10^5` and `0 <= nums[i] <= 2 * 10^5`. The source rebuilt this statement from a one-line mention, so the real wording is not confirmed. The source showed no example. Ours are `[2, 0, 0]` gives true, `[1, 5, 0]` gives false, and `[4, 0, 2, 0, 0]` gives true.

## Follow-ups

The source lists no follow-up from an interviewer. It only advises you to time your code on your own random array with `n = 10^5` before you submit. The questions below are ours.

1. Return the visited indices as well as the score.
2. How many legal step lengths exist below `10^5`, and how much work does that mean?
3. Does a sliding-window maximum, as in the classic Jump Game VI, solve this problem?
4. What changes when the step of length 1 is removed?
5. What changes when the set of legal steps is an arbitrary list?

## Assumptions

- An empty array is invalid, so the code raises `ValueError`. The source guarantees at least one element.
- For `n = 1` the answer is `arr[0]`, because no move is needed.
- A legal step length is a decimal number whose last digit is 3 and which is prime. The number 3 itself counts.
- A move may land exactly on index `n - 1`, and it may not go past it.
- When several walks share the best score, the score is the same, and any of those walks is a valid path.
- The end is reachable for every valid input of the base problem, because the step of length 1 is legal from every index before the last.
- In V1 a jump with `d == nums[i]` is legal, a list with one element returns `True`, and an empty list or a negative value raises `ValueError`.
- V1 takes a Python list. Reading the numbers from standard input is left to the caller.
