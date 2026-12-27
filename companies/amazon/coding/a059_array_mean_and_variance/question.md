# a059: Mean and variance in NumPy, then maximum likelihood

**Kind:** coding | **Topic:** ML coding from scratch | **Roles:** RS (Research Scientist), MLE, asked in an Applied Scientist loop for the Ads team | **Level:** L6 | **Round:** onsite coding, round 4, with about 15 minutes left for code | **Reported month:** Sep 2026 | **Difficulty:** not stated | **Frequency:** single report | **Mentions:** 1

**Source:** a reported Amazon interview (Sep 2026). The full question page and the candidate's own report were available. The candidate described the task in a few sentences. The exact input format below comes from the source's practice version, and the interview itself did not state one.

## Problem

Write a NumPy function that returns the mean and the variance of an array of numbers. The interviewer did not give the array shape, the axis or the variance convention, so agree on these before you write code. The bank's name is `mean_and_variance(values, axis=None, ddof=0)`:

- With `axis=None`, use every element and return two floats.
- With an integer `axis`, return one mean and one variance for each group along that axis. The result has the input shape without that axis.
- The variance divides by `N - ddof`, where `N` is the number of values in a group and `ddof` is 0 or 1.

Write the arithmetic yourself, and do not call `np.mean`, `np.var` or `np.std`.

**Practice version with exact input and output:** You get `n` real samples. Assume that they are independent draws from one normal distribution with unknown mean and unknown variance. Report the maximum-likelihood estimates of both. The variance estimate divides by `n`, not by `n - 1`.

- **Input:** The first line holds `n`. The second line holds `n` numbers with spaces between them.
- **Output:** Print one line with the estimated mean, a space and the estimated variance. Both have six decimals.

The bank's name is `solve(text)`. It takes the whole input as a string and returns the output line.

The behavioral part took most of the round in the report, so plan for 15 minutes in all.

## Examples

These two examples come from the source and use the practice format.

| Input | Output |
|---|---|
| `4` then `1 2 3 4` | `2.500000 1.250000` |
| `3` then `5 5 5` | `5.000000 0.000000` |

These examples are mine and use the array function.

| `values` | `axis` | `ddof` | Mean | Variance |
|---|---|---|---|---|
| `[1, 2, 3, 4]` | None | 1 | 2.5 | 5/3 |
| `[[1, 2, 3], [4, 5, 9]]` | None | 0 | 4 | 20/3 |
| `[[1, 2, 3], [4, 5, 9]]` | 0 | 0 | `[2.5, 3.5, 6]` | `[2.25, 2.25, 9]` |
| `[[1, 2, 3], [4, 5, 9]]` | 1 | 1 | `[2, 6]` | `[1, 7]` |
| `[[1, 2], [3, 7]]` | 1 | 0 | `[1.5, 5]` | `[0.25, 4]` |
| `[1e9+4, 1e9+7, 1e9+13, 1e9+16]` | None | 0 | `1e9+10` | 22.5 |

## Constraints

- In the practice version, $1 \le n \le 200000$. The source gives no bound on the size of the numbers.
- The source gives no limits for the array function.

## Variants

1. **Both variance conventions:** Support the divisor `N` and the divisor `N - 1`. The source's preparation notes suggest this, and `ddof` covers it.
2. **Any axis:** Support a vector, a matrix and higher dimensions. The source's preparation notes suggest an axis argument.
3. **Values arrive one at a time:** Report the count, mean and variance at any moment, with memory that does not grow with the number of values. The source mentions streaming input in one line. The bank's name is the class `RunningMoments`, with `add(value)`, `count()`, `mean()` and `variance(ddof=0)`.
4. **Several machines:** Combine two `RunningMoments` objects into one that covers both sets of values, without going back to the data. The bank's name is `merge(other)`. This variant is mine.

## Follow-ups

The source says only that the follow-up discussed maximum-likelihood estimation in connection with the mean and the variance. The candidate reported that this part was hard to follow. Follow-ups 1 and 2 are the source's preparation points, and the rest are mine.

1. **Derive the estimates:** Write the log-likelihood of independent normal samples, take the derivatives, and show which mean and variance maximize it. The bank's names are `normal_log_likelihood(values, mean, variance)` and `normal_log_likelihood_gradient(values, mean, variance)`, which returns the two partial derivatives.
2. **Compare the divisors:** Why does maximum likelihood give `N` when many textbooks use `N - 1`? Which one would you use?
3. **Constant data:** What happens to the likelihood when all samples are equal, or when there is only one sample?
4. **Known mean:** What is the estimate of the variance if someone tells you the true mean, and is it biased?
5. **A different model:** What do you get if the noise is not normal, for example Laplace or Bernoulli?
6. **Link to model training:** How does this relate to the squared-error loss in regression?

## Assumptions

- **Default convention:** `ddof` is 0, which matches the source's practice version. Any value other than 0 or 1 raises `ValueError`.
- **Axis:** `axis=None` uses every element. A negative axis counts from the last axis, as in NumPy. An axis outside the range, a bool or a non-integer raises `ValueError`.
- **Empty input:** A group with no values raises `ValueError`, because its mean is not defined. When there are no groups at all, such as shape `(0, 3)` with `axis=1`, the results are empty arrays.
- **One value:** The variance is 0 with `ddof=0`. With `ddof=1` it raises `ValueError`.
- **Element types:** Integers, booleans and floats are converted to 64-bit floats. Text, complex numbers, ragged lists and a single bare number raise `ValueError`. So does a Python integer that is too large for a 64-bit integer type, because NumPy stores it as an object.
- **NaN and infinity:** Both raise `ValueError`. Nothing is skipped silently.
- **Size of the numbers:** Sums and squares are assumed to fit in a 64-bit float.
- **Practice input:** Any whitespace may separate the numbers. A count that does not match the numbers, a malformed number, an underscore or a non-ASCII digit raises `ValueError`.
- **Rounding:** Output uses Python's `.6f` format. A tiny negative mean therefore prints as `-0.000000`.
- **Single numbers:** A value for `add`, and the mean and the variance for the two likelihood functions, must be finite real numbers that fit in a float. Anything else raises `ValueError`.
- **Constant data:** The practice version reports a variance of 0, as the source's second example does. The two likelihood functions need a variance greater than 0 and raise `ValueError` otherwise.
