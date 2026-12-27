# a044: Bootstrap mean and confidence interval

**Kind:** coding | **Topic:** ML coding from scratch | **Roles:** RS (Research Scientist), MLE | **Level:** not stated | **Round:** phone screen | **Reported:** Aug 2026 | **Mentions:** 1 | **Difficulty:** medium

**Source:** a reported Amazon interview (Aug 2026). The full question page was available. It is short, and it gives no examples, no function signature and no limits.

## Problem

You have a list of $n$ numbers, which is one sample from an unknown population. You want to know how much the sample mean would change if you could collect the data again, but you cannot collect more data.

Use the bootstrap to answer this. One bootstrap resample is a new list of $n$ values picked from the original sample with replacement, so a value can appear many times or not at all. Repeat this for a chosen number of draws $B$, and compute the mean of each resample.

Write code that returns:

1. The $B$ resample means, which form the bootstrap distribution of the sample mean.
2. A confidence interval for the population mean, taken from that distribution.

The drill uses these functions:

- `bootstrap_means_loop(sample, draws, seed)` returns the $B$ means, and it may use a Python loop.
- `percentile_interval(values, confidence)` returns the central interval of a list of values.
- `bootstrap_mean_interval(sample, draws, confidence, seed, method)` returns the sample mean, the bootstrap standard error and the two interval ends.

## Examples

The source shows no examples. All of these are mine.

**Example 1:** The sample is `[0, 1]`. A resample mean is `0`, `0.5` or `1`, with exact probabilities `1/4`, `1/2` and `1/4`. The observed shares get close to these numbers as the number of draws grows.

**Example 2:** The sample is `[5, 5, 5]`. Every resample mean is `5`, so the standard error is `0` and the interval is `(5, 5)`.

**Example 3:** `percentile_interval([0, 1, 2, ..., 100], 0.95)` returns `(2.5, 97.5)`.

**Example 4:** `percentile_interval([40, 10, 30, 20], 0.5)` returns `(17.5, 32.5)`.

**Example 5:** The sample is `[2, 4, 4, 5, 7, 9, 11, 14]`, with 20,000 draws and 95% confidence. The mean is `7`, the standard error is about `1.35`, and the interval is about `(4.5, 9.75)`. The last digits depend on the random seed.

## Constraints

The source gives no limits. This entry uses the following ones.

- The sample is a non-empty one-dimensional list of finite numbers.
- An interval needs at least 2 sample values and at least 2 draws.
- The confidence level is strictly between 0 and 1.
- Typical sizes are $n$ up to about 10,000 and $B$ from 1,000 to 10,000.
- Python with NumPy is allowed, because the source asks for NumPy.

## Variants

1. **Loop version (source):** Write the resampling with an explicit Python loop. This is `bootstrap_means_loop`.
2. **NumPy version (source):** Remove the explicit Python `for` loop. This is `bootstrap_means_vectorized`. The source suggests that you run both versions with one fixed seed and check that their distributions are comparable.
3. **Limited memory (mine):** Return the same kind of result while holding at most `max_cells` resampled values at a time. This is `bootstrap_means_limited_memory`.
4. **Any statistic (mine):** Bootstrap a median, a maximum or another statistic with the same code. This is `bootstrap_statistic`. The statistic you pass receives a 2-D array of resamples and the keyword `axis`, and it returns one value per resample, as `np.mean`, `np.median` and `np.max` do.
5. **Basic interval (mine):** Support a second interval convention that reflects the percentile interval around the sample mean. This is `method="basic"`.

## Follow-ups

The first two come from the source, and the rest are mine.

1. Which statistics does the bootstrap estimate well, and for which ones can it be unreliable? The source says that this question is meant to probe your understanding, so give the assumptions behind your answer. It also suggests a rehearsed two-minute explanation of percentile intervals, the limits of small samples, and why extremes behave differently from smooth averages.
2. Can you remove the explicit Python `for` loop with NumPy?
3. How do you choose the number of draws?
4. What does the 95% interval mean, and what goes wrong with a small sample?
5. What changes when the observations depend on each other, as in a time series or repeated visits by one user?
6. How would you run this on data that is too large for one machine?

## Assumptions

The source leaves the number of draws, the confidence level, the seed behavior and the interval type open, and it tells candidates to ask about them. This entry makes these choices.

- **Resample size:** Each resample has exactly $n$ values, the same size as the sample.
- **Defaults:** The defaults are 10,000 draws, 95% confidence and the percentile interval.
- **Percentile rule:** The probability left outside is split equally between the two tails. A quantile $q$ of $m$ sorted values sits at position $q(m-1)$, with linear interpolation between neighbors.
- **Basic rule:** The basic interval is $(2\bar{x} - \text{high}, 2\bar{x} - \text{low})$, where low and high are the percentile ends and $\bar{x}$ is the sample mean.
- **Ties:** Equal sample values stay separate items, so a value that appears twice is twice as likely to be picked. An interval of zero width is valid when all values are equal.
- **Seed:** The same integer seed gives the same result from the same function. `None` gives a fresh random result. The global NumPy random state is never touched. Two different functions only need comparable distributions for one seed.
- **Standard error:** It is the standard deviation of the resample means with divisor $B - 1$.
- **One value:** The mean functions accept a sample of size 1. The interval function raises `ValueError`, because one value says nothing about spread.
- **Invalid input:** An empty or nested sample, a NaN, an infinity, a draw count that is not a positive integer, a confidence outside $(0, 1)$, or an unknown method raises `ValueError`. A confidence of `95` is an error and does not mean 95%.
- **Memory limit:** `max_cells` must be at least $n$, or the function raises `ValueError`. The returned array does not count toward the limit.
- **Number type:** All values become 64-bit floats, and their sum is assumed to fit in that type.
- **Independence:** The observations are independent and come from one population.
