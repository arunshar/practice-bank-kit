# Solution: split conformal intervals for tram arrival times

## Clarifying questions

- **Were the calibration trams used in training?** No. The method needs errors that look like the errors on new trams, and training errors are usually too small.
- **What happens with too few calibration trams?** The interval becomes infinite. This is the honest answer, because the data cannot support a finite range at that rate.
- **How do repeated scores count?** Each one takes its own rank.
- **Why is `alpha` a fraction?** The rank uses a ceiling, so a tiny rounding error can move it by a full step.

## Brute force

The definition works directly with a new outcome `y`. Compute the score of `y`, and count how many calibration scores are at least as large. The conformal p-value is that count plus one, divided by `n + 1`. The outcome belongs to the interval when its p-value is greater than `alpha`.

A direct program would test many values of `y` and scan all scores for each one. That costs O(n) per value, and it covers only a grid of outcomes. The test file uses this definition as the oracle.

## Key idea

The p-value depends on `y` only through its score, and it never increases when the score grows. The accepted scores are therefore all scores up to one threshold. The threshold is the `k`-th smallest calibration score with `k = ceil((n + 1) * (1 - alpha))`.

If `k = n + 1`, no calibration score is large enough to act as a threshold, so the interval is infinite. If `k <= n`, turn the threshold back into minutes by multiplying by the scale of the new tram.

## Correctness argument

**The threshold matches the definition:** Let `s` be the score of the new outcome, and let `s_(k)` be the `k`-th smallest calibration score.

- If `s <= s_(k)`, then at least `n - k + 1` calibration scores are at least `s`. The p-value is at least `(n - k + 2) / (n + 1)`. Because `k < (n + 1)(1 - alpha) + 1`, this value is greater than `alpha`.
- If `s > s_(k)`, then at most `n - k` calibration scores are at least `s`. The p-value is at most `(n - k + 1) / (n + 1)`. Because `k >= (n + 1)(1 - alpha)`, this value is at most `alpha`.

**The coverage promise holds:** Suppose that the `n` calibration scores and the new score are exchangeable. This means that every order of the `n + 1` scores is equally likely. If the scores are distinct, the rank of the new score is equally likely to be any number from 1 to `n + 1`. The new score is inside the interval when its rank is at most `k`. The probability is `k / (n + 1)`, which is at least `1 - alpha`. Ties can only raise this probability.

Without ties the probability is also below `1 - alpha + 1 / (n + 1)`, because the ceiling adds less than one rank.

## Complexity

Sorting the scores takes O(n log n) time. The intervals take O(m) time. The memory use is O(n + m). A selection algorithm would find the `k`-th score in O(n) expected time, but sorting 200,000 numbers is already fast.

## Worked rank example

With `n = 149` and `alpha = 0.18`, the exact product is `150 * 0.82 = 123`, so the rank is 123. In Python, `math.ceil(150 * (1 - 0.18))` returns 124, because the floating-point product is slightly larger than 123. This error makes the interval wider than needed. Rounding in the other direction would break the promise.

## Follow-up answers

**1. The reason for `n + 1`:** The new tram is one more member of the group. Its rank is among `n + 1` scores. Using `n` in the formula ignores the new tram and can give a coverage below the promise. For example, let `n = 9` and `alpha = 1/10`. The rank `ceil(9 * 0.9) = 9` happens to agree there. With `n = 10` the short formula gives rank 9 and coverage 9/11, which is about 81.8%. The correct rank is `ceil(9.9) = 10`, and its coverage is 10/11, which is about 90.9%.

**2. The meaning of the promise:** The promise is an average over the random draw of the calibration set and the new tram. It does not say that every hour of the day or every stop is covered at that rate.

For one fixed calibration set the true coverage varies. For continuous scores it follows a Beta distribution with parameters `k` and `n + 1 - k`. With `n = 99` and `alpha = 0.1`, the rank is 90 and the distribution is Beta(90, 10). Its mean is 0.90, and its standard deviation is `sqrt(0.9 * 0.1 / 101)`, which is about 0.030. A larger calibration set reduces this spread.

**3. One promise per line:** Split the calibration set by tram line and compute one threshold per line. The same argument then holds inside each line. Each line needs enough data. At `alpha = 1/10`, a line with fewer than 9 calibration trams gets an infinite interval. Small lines can be grouped by a rule that is chosen before looking at the calibration errors.

**4. A timetable change:** The old scores and the new scores are no longer exchangeable, so the promise is lost. Collect fresh calibration data after the change, and use wider intervals until enough data exists. A sliding window adapts faster, but its promise is only approximate. If the change affects only the mix of inputs, and the ratio of new to old input densities is known, weighted conformal prediction restores a similar promise. In every case, track the observed coverage over time and raise an alarm when it falls.

## Pitfalls

- A library quantile function often interpolates between scores or uses `n` instead of `n + 1`.
- Returning the largest score when `k > n` gives a finite interval that lacks the promised coverage.
- Zero-based indexing makes `scores[k]` one rank too high.
- Computing the scale model on the calibration set breaks the exchangeability of the scores.
- Trams that run one behind the other have related delays. A random split of single trips can hide this, so calibrate on whole days when the new data will come from new days.
