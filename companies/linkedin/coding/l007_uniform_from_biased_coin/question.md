# l007: Uniform 0 to 6 sampler from a biased coin

**Kind:** coding. **Topic:** probability and statistics. **Roles:** SWE, MLE. **Level:** untagged. **Round:** phone screen and onsite coding, 55 minutes. **Reported month:** last asked Sep 2026. **Mentions:** 3 related discussions, with 1 report in the Q4 window. **Difficulty:** medium.

**Source:** a reported LinkedIn interview (Sep 2026). The full question page was available.

## Problem

You have one source of randomness, a function that behaves like an unfair coin. Each call is independent of the others. A call returns 0 with probability p and 1 with probability 1 - p. The value of p is the same on every call, but nobody tells you what it is.

Write a function that returns an integer from 0 to 6. Each of the seven integers must come out with probability exactly 1/7, whatever p is. Your function may use the coin and ordinary arithmetic. It may not use any other random source.

The source names the two functions `getRandom01Biased()` and `getRandom06Uniform()`. This bank passes the coin in as an argument, so that a test can supply its own coin:

```python
def get_random_06_uniform(coin: Callable[[], int]) -> int: ...
```

## Examples

The output is random, so an example fixes the distribution and not one value.

| Hidden p | Required probability of each of 0, 1, 2, 3, 4, 5, 6 | Origin |
|---|---|---|
| 0.3 | 1/7 | from the source |
| 0.5 | 1/7 | mine |
| 0.9 | 1/7 | mine |

The source also prints a worked table for p = 0.3. That table shows the method, so it is in `solution.md`. Open it after your attempt.

## Constraints

- The source gives no numeric limits. The limits below are mine.
- 0 < p < 1, and p is unknown to your function.
- The probabilities must be exact. An answer that is only close to 1/7 does not count.
- With p = 1/2, the mean number of coin calls per output should stay below 20.

## Variants

1. **Reverse direction (from the source, MLE phone screen):** This part comes after the main problem. You now have a fair coin, `getRandom01Uniform()`, and you are given a value p. Write `getRandom01Biased(p)`, which returns 0 with probability p and 1 with probability 1 - p. In this bank it is `get_random_01_biased(p, fair_coin)`.
2. **Reverse direction with fewer calls (mine):** Meet the same contract with a mean of at most 2 fair coin calls for every p. In this bank it is `get_random_01_biased_few_calls(p, fair_coin)`.

## Follow-ups

1. Can the main function run in O(1) time in the worst case? (from the source)
2. Extend it to a uniform integer in [0, N) for any N. In this bank it is `get_random_below(n, coin)`. (from the source)
3. Sample a point uniformly from a disk. In this bank it is `random_point_in_disk(radius, unit_random)`. The source says that this is sometimes asked as a tangent. (from the source)
4. Solve the reverse direction, which is Variant 1. (from the source)
5. What is the expected number of biased coin calls per output? (from the source notes)
6. What happens if the coin is broken and returns the same value every time? (mine)

## Assumptions

1. **Coin calls:** They are independent and share one fixed p. The method relies on both facts.
2. **Range of p in the main problem:** 0 < p < 1. If p is 0 or 1, the coin carries no randomness and the function does not return.
3. **Coin output:** It must equal 0 or 1. Any other value raises `ValueError`.
4. **Meaning of p:** It is the probability of returning 0 in every part, which is the source's convention.
5. **Type of p in the reverse direction:** The source leaves this open. I accept an `int`, a `Fraction` or a `float`. A `float` stands for the exact binary fraction that it stores, so 0.1 is not 1/10. A caller who wants 1/10 passes `Fraction(1, 10)`. Nothing is rounded.
6. **End points in the reverse direction:** p = 0 returns 1 and p = 1 returns 0, and neither case calls the coin. A value outside [0, 1], NaN, infinity, a `bool` or another type raises `ValueError`.
7. **Range size N:** It is an `int` of at least 1. N = 1 returns 0 and does not call the coin. A zero, a negative number, a `bool` or a non-integer raises `ValueError`.
8. **Mean cost for N:** With p = 1/2 and N of at least 2, the mean number of coin calls must stay below 8 * ceil(log2 N).
9. **Mean cost in Variant 1:** For p = a/b in lowest terms with 0 < p < 1, the mean number of fair coin calls must stay below 2 * ceil(log2 b).
10. **Disk:** It is centered at the origin. A radius of 0 returns (0.0, 0.0). A negative, NaN or infinite radius raises `ValueError`. `unit_random` returns a float in [0, 1). Floating-point rounding may put a point outside the edge by a relative error of about 1e-12, and the tests allow that.
