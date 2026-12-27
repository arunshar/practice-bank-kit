# a044: Bootstrap mean and confidence interval, solution

**Clarifying questions:**

- How many draws do you want, and which confidence level? I will default to 10,000 and 95%.
- Which interval convention do you want? I will use the percentile interval unless you prefer another one.
- Should a fixed seed give a repeatable result? I will take a seed and keep the random generator local.
- Are the observations independent? The plain bootstrap assumes that they are.
- What should happen with an empty sample, a NaN or a single value? I will raise an error for these in the interval function.

**Brute force:** The exact bootstrap distribution lists all $n^n$ equally likely ordered resamples and takes the mean of each one. This costs $O(n \cdot n^n)$ time, so it only works for tiny samples. The tests use it as the reference answer. The practical first version is a Python loop that draws $B$ random resamples, and it costs $O(Bn)$ time.

**Optimal approach:** The sample stands in for the population. Drawing from the sample with replacement imitates collecting new data, so the spread of the resample means estimates the spread of the real sample mean.

The code has two separate steps:

1. Draw a $B \times n$ matrix of random indices from $0$ to $n-1$. Each row is one resample.
2. Look up the values with `data[indices]`, then take the mean of each row with `axis=1`.

The interval is the middle part of those $B$ means. For 95%, the ends are the 2.5% and 97.5% quantiles.

```python
rng = np.random.default_rng(seed)
indices = rng.integers(0, n, size=(draws, n))
means = data[indices].mean(axis=1)
low, high = np.quantile(means, [0.025, 0.975])
```

There is an exact check for this code. Given the sample, one resample mean has expected value $\bar{x}$ and variance $\hat{\sigma}^2 / n$, where $\hat{\sigma}^2 = \frac{1}{n}\sum_i (x_i - \bar{x})^2$. For `[2, 4, 4, 5, 7, 9, 11, 14]` the formula gives $\sqrt{14.5/8} \approx 1.346$. A run with 20,000 draws and seed 0 gave a standard error of 1.337 and the interval $(4.5, 9.75)$.

**Why it is optimal:** Direct simulation picks $n$ values for each of $B$ resamples, so any method that generates every pick does at least $Bn$ steps. The NumPy version matches that count and moves the work into compiled code. This argument covers direct simulation only. For the mean alone, the normal formula $\bar{x} \pm 1.96\, s/\sqrt{n}$ needs just $O(n)$ time, where $s$ is the sample standard deviation. The bootstrap is worth its cost when no simple formula exists or when the distribution is skewed.

**Complexity:**

| Version | Time | Extra memory |
|---|---|---|
| Python loop | $O(Bn)$ | $O(n + B)$ |
| NumPy matrix | $O(Bn)$ | $O(Bn)$ |
| NumPy in blocks | $O(Bn)$ | $O(\text{max cells} + B)$ |
| Interval from the means | $O(B \log B)$ with a sort, or $O(B)$ expected with selection | $O(B)$ |

With $n = 200$ and $B = 10{,}000$, one run on my machine took 0.18 seconds for the loop and 0.008 seconds for the matrix version. The exact ratio depends on the machine and the sizes.

**Variants:**

- **Loop version:** `bootstrap_means_loop` draws one row of indices at a time and adds the values up. It is easy to explain on a whiteboard.
- **NumPy version:** `bootstrap_means_vectorized` uses the index matrix above. The looping still happens, but it happens inside NumPy.
- **Limited memory:** `bootstrap_means_limited_memory` handles `max_cells // n` rows at a time. It creates the generator once, before the first block. The last block may be shorter. `bootstrap_mean_interval` uses this version, so the default 10,000 draws stay cheap in memory for a large sample.
- **Any statistic:** `bootstrap_statistic` passes the resampled matrix to `np.median`, `np.max` or another function that reduces along an axis.
- **Basic interval:** The percentile interval uses the quantiles of the resample means directly. The basic interval uses the quantiles of the error, which is the resample mean minus $\bar{x}$. This gives $(2\bar{x} - \text{high}, 2\bar{x} - \text{low})$. For the sample above it is $(4.25, 9.5)$, so the two conventions differ when the distribution is skewed.

**Follow-ups:**

1. **Which statistics work well?** The bootstrap works when two conditions hold. The sample must represent the population well, and the statistic must change smoothly when a few observations change.
   - **Mean:** It works well for independent data with finite variance. It fails when the variance is infinite, because one huge value controls the result.
   - **Variance:** It works for large samples when the fourth moment is finite. It converges slowly with heavy tails.
   - **Median:** The source mentions one answer that called the median unsuitable, and that answer marked its own list as uncertain. I would not call it unsuitable. The median bootstrap is valid for large samples when the density is positive and continuous near the median. The resampled median takes few distinct values, so it is rough for small samples, and it can fail when the density is zero there.
   - **Minimum and maximum:** The plain bootstrap fails for these. A resample can never go beyond the sample maximum. It contains the sample maximum with probability $1 - (1 - 1/n)^n$, which tends to $1 - 1/e \approx 0.632$. The bootstrap distribution therefore keeps a large spike at one point, while the true distribution of the maximum of continuous data has no spike. Extreme quantiles have a similar problem.

   I checked this with a small simulation. The table shows how often the 95% percentile interval contained the true value, over 2,000 trials with 1,000 draws each.

   | $n$ | Mean, exponential data | Median, exponential data | Maximum, uniform data | Mean, Pareto data with infinite variance |
   |---|---|---|---|---|
   | 10 | 0.862 | 0.941 | 0.000 | 0.583 |
   | 30 | 0.920 | 0.934 | 0.000 | 0.670 |
   | 100 | 0.939 | 0.941 | 0.000 | 0.708 |

   For uniform data on $(0, 1)$ the target is the endpoint 1. Every sample maximum is below it, so the interval never reaches it. Better tools for extremes are an $m$-out-of-$n$ bootstrap, which uses resamples smaller than $n$, or a model from extreme value theory.

2. **Can you remove the loop?** Yes. Draw all indices as a $B \times n$ matrix, look up the values, and reduce along `axis=1`. The cost is memory. With $B = 10{,}000$ and $n = 10{,}000$, the matrix has $10^8$ cells. The 64-bit indices and the 64-bit values then need about 0.8 GB each. Working in blocks fixes this. For the mean, one can also draw how many times each item is picked with `rng.multinomial(n, [1/n] * n, size=draws)` and multiply the counts by the data.

3. **How many draws?** More draws reduce only the simulation noise. The noise in the bootstrap mean has standard error of about $\text{SE}/\sqrt{B}$. A standard error is often stable with a few hundred to 1,000 draws, but interval ends sit in the tails and need more. I would use 10,000, repeat with another seed, and add draws if the ends move by an amount that matters. More draws do not fix a small or biased sample.

4. **What does the interval mean?** If we repeated the whole study many times, about 95% of the intervals built this way would contain the true mean. It is not a 95% probability statement about this one interval. With a small sample, percentile intervals are often too narrow, and the table shows 0.862 for exponential data with $n = 10$. One reason is that the bootstrap variance uses divisor $n$, so it is smaller than the usual estimate by the factor $(n-1)/n$. The bootstrap-t and BCa (bias-corrected and accelerated) intervals often do better on skewed data.

5. **What about dependent data?** Picking single rows breaks the dependence, and with positive correlation the interval becomes too narrow. For repeated visits, resample whole users and keep all of their rows. For a time series, resample blocks of neighboring points. The unit of resampling must match the unit that is independent.

6. **What about very large data?** Each row can receive an independent Poisson(1) count for every draw. Each machine keeps the running weighted sum and the total weight for each of the $B$ draws, and the results are added at the end. This needs one pass and $O(B)$ memory per machine. The resample size is then random, so divide by the total weight. For a plain mean with a huge $n$ and finite variance, the normal interval is usually enough.

The simulation used this code, with `solution.py` on the path. I ran it once with the seeds shown.

```python
import numpy as np
from solution import bootstrap_statistic, percentile_interval

def coverage(draw, statistic, truth, n, trials=2000):
    rng = np.random.default_rng(0)
    hits = 0
    for trial in range(trials):
        values = bootstrap_statistic(draw(rng, n), statistic, 1000, trial)
        low, high = percentile_interval(values, 0.95)
        hits += low <= truth <= high
    return hits / trials

exponential = lambda rng, n: rng.exponential(size=n)
uniform = lambda rng, n: rng.random(n)
pareto = lambda rng, n: 1 + rng.pareto(1.5, n)  # mean 3, infinite variance
for n in (10, 30, 100):
    print(n, coverage(exponential, np.mean, 1.0, n),
          coverage(exponential, np.median, np.log(2), n),
          coverage(uniform, np.max, 1.0, n),
          coverage(pareto, np.mean, 3.0, n))
```

**Pitfalls:**

- Sampling without replacement gives a reordering of the sample, so every mean is the same and the interval has zero width.
- The upper end of `rng.integers(0, n)` is excluded. Writing `n - 1` there means that the last item is never picked.
- Creating a new generator with the same seed inside the loop repeats the same resample each time.
- Reducing along `axis=0` gives $n$ numbers instead of $B$ numbers.
- The standard deviation of the resample means is already the standard error. Dividing it by $\sqrt{n}$ again is wrong.
- A 95% interval cuts 2.5% from each side. Cutting 5% from each side gives a 90% interval.
- A NaN in the data spreads to most of the resample means, so check the input first.
- The loop and matrix versions can use random numbers in a different order. Compare their distributions, and do not promise equal arrays across NumPy versions.

**How to say it in the interview:**

1. "I will first confirm the number of draws, the confidence level, the seed behavior and the interval type."
2. "The sample stands in for the population, so I resample $n$ values with replacement and record the mean. The spread of those means estimates the uncertainty of my sample mean."
3. "I will write the loop first, because it is easy to check. For the sample `[0, 1]` the means must be 0, 0.5 and 1 with shares of a quarter, a half and a quarter."
4. "To remove the loop, I draw a matrix of indices and reduce each row. The time stays at $B$ times $n$, and the memory grows to the same size, so I would use blocks for large inputs."
5. "The percentile interval takes the 2.5% and 97.5% quantiles. It can be too narrow for small or skewed samples." The source suggests that you rehearse this step and the next one as a two-minute talk.
6. "The bootstrap suits smooth statistics such as a mean with finite variance. It fails for the maximum, because a resample repeats the sample maximum about 63% of the time and can never go past it."
