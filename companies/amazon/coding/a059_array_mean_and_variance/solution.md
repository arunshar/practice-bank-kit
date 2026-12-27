# a059: Mean and variance in NumPy, then maximum likelihood, solution

**Clarifying questions:**

- What is the shape of the array, and do you want one result or one per row or column? I will take an `axis` argument, with None meaning all elements.
- Should the variance divide by $N$ or $N-1$? I will default to $N$ and expose the choice as `ddof`.
- May I call `np.mean` and `np.var`? I will write the arithmetic and use the built-ins only as a check.
- What should happen with an empty array, a NaN or an integer array? I will raise an error for the first two and convert integers to float64.
- For the likelihood part, which model do you assume? I will take independent normal samples and say so aloud.

**Brute force:** The variance can be computed with no mean at all, from every ordered pair:

$$\hat{\sigma}^2 = \frac{1}{2N^2} \sum_i \sum_j (x_i - x_j)^2$$

This costs $O(N^2)$ time. The tests use it with exact fractions as an independent reference answer.

**Optimal approach:** Make two passes. The first pass finds the mean. The second pass averages the squared distances from that mean.

```python
data = np.asarray(values, dtype=np.float64)
count = data.size if axis is None else data.shape[axis]
mean = data.sum(axis=axis, keepdims=True) / count
centered = data - mean
variance = (centered ** 2).sum(axis=axis) / (count - ddof)
```

The key detail is `keepdims=True`. It leaves the reduced axis in place with length 1, so each value is matched with the mean of its own group. `solution.py` adds the input checks to this core.

There is a one-pass formula, $\frac{1}{N}\sum x_i^2 - \bar{x}^2$, and I would not use it on floats. It subtracts two large numbers that are nearly equal. For `[1e9+4, 1e9+7, 1e9+13, 1e9+16]` the true variance is 22.5. I ran both versions, and the one-pass formula returned $-128$ while the two-pass version returned 22.5.

**Why it is optimal:** The mean depends on every value. If an exact algorithm skipped one value, changing that value would change the true mean while the output stayed the same. So every value must be read, which takes at least $N$ steps. The two passes take $O(N)$ steps, so the time is optimal up to a constant.

**Complexity:**

| Version | Time | Extra memory |
|---|---|---|
| All pairs | $O(N^2)$ | $O(1)$ |
| Two passes in NumPy | $O(N)$ | $O(N)$ for the centered copy |
| `RunningMoments` | $O(1)$ per value | $O(1)$ |
| `merge` | $O(1)$ | $O(1)$ |

Here $N$ is the total number of elements in the array.

**Variants:**

- **Both conventions:** The divisor is $N - \text{ddof}$. The code checks $N > \text{ddof}$ first, because NumPy would only warn and return NaN.
- **Any axis:** `keepdims=True` handles every axis with the same line. For the return value, `np.squeeze(mean, axis=axis)` removes only the reduced axis.
- **Values arrive one at a time:** This is Welford's method. Keep the count $n$, the mean $m$ and the sum of squared deviations $S$. For a new value $x$, set $d = x - m$, then $m \leftarrow m + d/n$ with the new $n$, then $S \leftarrow S + d\,(x - m)$ with the new $m$. The variance is $S/n$ or $S/(n-1)$.
- **Several machines:** Let $\delta = m_b - m_a$ and $n = n_a + n_b$. Then

$$m = m_a + \delta \frac{n_b}{n}, \qquad S = S_a + S_b + \delta^2 \frac{n_a n_b}{n}$$

  The last term is the spread between the two group means. Averaging the two variances would miss it.

**Follow-ups:**

1. **Derive the estimates:** Independence turns the joint density into a product, and the log turns the product into a sum. With $v = \sigma^2$:

   $$\ell(\mu, v) = -\frac{n}{2}\log(2\pi v) - \frac{1}{2v}\sum_i (x_i - \mu)^2$$

   The two partial derivatives are:

   $$\frac{\partial \ell}{\partial \mu} = \frac{1}{v}\sum_i (x_i - \mu), \qquad \frac{\partial \ell}{\partial v} = -\frac{n}{2v} + \frac{1}{2v^2}\sum_i (x_i - \mu)^2$$

   Setting the first to zero gives $\hat{\mu} = \bar{x}$. Setting the second to zero gives $\hat{v} = \frac{1}{n}\sum_i (x_i - \bar{x})^2$.

   A zero derivative is not yet a maximum, so I would add this short argument. Let $S = \sum_i (x_i - \bar{x})^2$ and assume $S > 0$. Then $\sum_i (x_i - \mu)^2 = S + n(\bar{x} - \mu)^2$. For every fixed $v$, this is smallest at $\mu = \bar{x}$ only. At that $\mu$, the derivative in $v$ equals $\frac{S - nv}{2v^2}$. It is positive below $S/n$ and negative above it, so $v = S/n$ is the single global maximum.

   The estimate of the standard deviation is $\sqrt{\hat{v}}$, because maximum-likelihood estimates carry over through a change of parameter.

2. **Compare the divisors:** The sample mean is fitted to the same data, so the samples sit closer to $\bar{x}$ than to the true $\mu$. Take expectations in $S = \sum_i (x_i - \mu)^2 - n(\bar{x} - \mu)^2$:

   $$E[S] = n\sigma^2 - n \cdot \frac{\sigma^2}{n} = (n-1)\sigma^2$$

   So $S/n$ is low by the factor $\frac{n-1}{n}$ on average, and $S/(n-1)$ is unbiased. This step needs independence and a finite variance, but it does not need normal data.

   Unbiased does not mean closer. For normal data the mean squared error is $\frac{2n-1}{n^2}\sigma^4$ for $S/n$ and $\frac{2}{n-1}\sigma^4$ for $S/(n-1)$, and the first is smaller. At $n = 5$ these are $0.36\,\sigma^4$ and $0.5\,\sigma^4$. I checked this with 200,000 standard normal samples of size 5 from `np.random.default_rng(0)`, which gave 0.363 and 0.505.

   I would use $N-1$ to report an estimate of a population variance or to build a $t$ interval. I would use $N$ for a likelihood fit, or when the array is the whole population. The gap disappears as $n$ grows. Also, $\sqrt{S/(n-1)}$ is not an unbiased estimate of $\sigma$.

3. **Constant data:** Here $S = 0$. At $\mu = \bar{x}$ the log-likelihood is $-\frac{n}{2}\log(2\pi v)$, which grows without bound as $v \to 0$. So no maximum exists over $v > 0$, and the reported 0 is a value on the boundary. A single sample has the same problem. In practice I would set a small floor on the variance or put a prior on it. Gaussian mixtures need the same fix when one component collapses onto one point.

4. **Known mean:** The estimate is $\frac{1}{n}\sum_i (x_i - \mu)^2$. It is unbiased, because nothing was fitted to the data first. This shows that the $n-1$ comes from estimating the mean.

5. **A different model:** The likelihood decides which statistic is best.
   - **Laplace noise:** The log-likelihood contains $-\sum_i |x_i - \mu|$, so the estimate of the center is a median. The scale is the mean absolute deviation from that median. This model reacts less to outliers.
   - **Bernoulli data:** The estimate of $p$ is the fraction of ones, which is again the sample mean. The model variance is then $\hat{p}(1-\hat{p})$, so it has no separate parameter.

   The sample mean and variance can be computed for any data. They are the maximum-likelihood estimates only under a model that leads to them.

6. **Link to model training:** Replace $\mu$ with a prediction $f_\theta(x_i)$ and keep $v$ fixed. Maximizing the log-likelihood over $\theta$ is then the same as minimizing the sum of squared errors. If the model also predicts $v$ for each input, the loss becomes $\frac{1}{2}\log v_i + \frac{(y_i - f_i)^2}{2v_i}$. The log term stops the model from claiming a huge variance everywhere.

**Pitfalls:**

- **Missing `keepdims`:** For a square matrix with `axis=1`, `data - mean` still runs and subtracts the wrong means. For `[[1, 2], [3, 7]]` it gives `[4.625, 3.125]`, and the right answer is `[0.25, 4]`. A non-square matrix usually raises an error, so test a square one.
- **Integer input:** Subtracting or squaring in a small integer type can overflow, and unsigned types wrap around below zero. Convert to float64 before the arithmetic.
- **Different library defaults:** `np.var` divides by $N$, while pandas `var` divides by $N-1$.
- **Variance and standard deviation:** The derivative with respect to $\sigma$ differs from the one with respect to $\sigma^2$. Say which parameter you use.
- **Constant floats:** `[0.1, 0.1, 0.1]` can give a variance near $10^{-34}$ because of rounding. Do not test for exactly 0.
- **Extra numbers in the practice input:** The source's sample code ignores numbers after the first $n$. The bank's version raises an error, which finds broken input earlier.

**How to say it in the interview:**

1. "Before I code, I want to agree on the axis, the divisor and the empty case. I will default to all elements and divide by $N$."
2. "I convert to float64, compute the mean with `keepdims`, subtract it, and average the squares. This takes linear time and one temporary copy."
3. "Let me check `[1, 2, 3, 4]`. The mean is 2.5, the squared deviations sum to 5, and the variance is 1.25, or 5/3 with $N-1$."
4. "For the likelihood, I assume independent normal samples. The log-likelihood is a sum, and its derivatives give the sample mean and the average squared deviation."
5. "So maximum likelihood divides by $N$. That estimate is low by the factor $(N-1)/N$ on average, because the mean was fitted to the same data."
6. "If the data does not fit in memory, I keep a count, a mean and a sum of squared deviations, and I can merge these across machines."
