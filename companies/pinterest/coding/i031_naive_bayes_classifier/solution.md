# i031: Naive Bayes from given formulas, solution

**Clarifying questions:**

- Is NumPy allowed for this problem?
- Does the variance divide by $n_c$ or by $n_c - 1$?
- What should I do when a feature has zero variance inside a class?
- Do you want only the label, or the posterior probabilities too?
- How should an exact tie be broken?
- Are the features numeric, or are some of them categories? For categories, which smoothing do the given formulas use?

**Brute force:** For each query, scan the training table again, compute the statistics of each class, and multiply the prior by all $d$ densities. With $m$ queries this takes $O(m n d)$ time. The product also fails in floating point. A standard normal density is at most about $0.4$, and $0.4^{2000}$ is far below the smallest float, so every class can get a score of 0. Very narrow curves cause the opposite failure, because their densities are large and the product overflows.

**Optimal approach:** Learn the statistics once, then score each class with logarithms. The source gives the same hint: add logarithms over the features, and take the class with the largest sum.

The logarithm is increasing, so the class with the largest product also has the largest logarithm of that product. The logarithm also turns the product into a sum, and a sum of 2000 ordinary numbers is safe. The denominator of the posterior is the same for every class, so the prediction can ignore it. The score is

$$s_c(x) = \log P(c) - \frac{1}{2} \sum_j \log(2 \pi \sigma^2_{cj}) - \sum_j \frac{(x_j - \mu_{cj})^2}{2 \sigma^2_{cj}}.$$

1. **Fit:** Group the rows by class. Compute the prior, the means and the variances. Raise each variance to at least `min_variance`.
2. **Precompute:** The first two terms do not depend on the query, so store them as one constant per class.
3. **Predict:** Compute $s_c(x)$ for each class and return the class with the largest value.
4. **Posterior:** Subtract the largest score from every score, take exponentials, and divide by their sum. The largest weight becomes exactly 1, so the sum cannot be 0. The shift multiplies the numerator and the denominator by the same factor, so the ratio does not change.

**Why it is optimal:** Suppose that a training method skips one feature value. Changing that value changes the mean of its class, so the method would give a wrong mean on one of the two tables. Exact training therefore reads all $n d$ values, and one pass over the groups does work in proportion to that. For a single query, the score of each class depends on $d$ means and $d$ variances. A method that keeps only these numbers has to look at all $C d$ pairs to give an exact posterior in general. This argument covers one query at a time. It does not give a lower bound for a large batch.

**Complexity:** Let $C$ be the number of classes. Training takes $O(n d)$ time. The fitted Gaussian model stores $O(C d)$ numbers, and grouping holds $O(n)$ row references plus one column at a time. A batch of $m$ queries takes $O(m C d)$ time and $O(m + C + d)$ extra space.

**Variants:**

1. **Gaussian version:** `GaussianNaiveBayes` is the base answer. `class_priors`, `feature_statistics` and `gaussian_density` match the given formulas one by one. The classifier does not multiply `gaussian_density` values, because of the underflow above.
2. **Unnamed likelihood, read as categorical:** `CategoricalNaiveBayes` counts how often each value appears in each class and column. The score is $\log P(c) + \sum_j [\log(N_{cjv} + \alpha) - \log(n_c + \alpha K_j)]$. Without smoothing, one count of zero would remove a class no matter what the other features say. Training takes $O(n d)$ expected time with hash tables, and one query takes $O(C d)$ expected time. If the assessment gives other formulas, follow those.
3. **NumPy allowed:** This version agreed with the plain Python code on 100 random tables when I ran it. It returns the smallest label on a tie, because `np.unique` sorts the classes.

```python
import numpy as np

def fit_predict(X_train, y_train, X, min_variance=1e-9):
    classes, y = np.unique(y_train, return_inverse=True)  # sorted classes
    counts = np.bincount(y)
    mean = np.stack([X_train[y == c].mean(axis=0) for c in range(len(classes))])
    var = np.stack([X_train[y == c].var(axis=0) for c in range(len(classes))])
    var = np.maximum(var, min_variance)
    constant = np.log(counts / len(y)) - 0.5 * np.log(2 * np.pi * var).sum(axis=1)
    diff = X[:, None, :] - mean[None, :, :]               # shape (m, C, d)
    scores = constant - (diff**2 / (2 * var)).sum(axis=2)  # shape (m, C)
    return classes[scores.argmax(axis=1)]
```

**Follow-ups:**

1. **A constant feature inside one class:** The variance is 0, so the density divides by zero. A floor on the variance fixes the crash. The floor is also a modeling choice. With a floor of $10^{-9}$, a query that is 1 unit away loses $5 \cdot 10^8$ from its score, so that feature decides the answer alone. A better floor is a small fraction of the feature's overall variance. A feature that is constant in the whole table carries no information about the class, so drop it.
2. **Large batches with NumPy:** The code above builds an array of shape $(m, C, d)$, which can use too much memory. Expand the square instead. The score is a constant plus $x \cdot (\mu_c / \sigma^2_c) - \frac{1}{2} x^2 \cdot (1 / \sigma^2_c)$, so two matrix products give all scores in an $(m, C)$ array. Center the features first, because the expansion loses precision when the means are large. Processing the batch in chunks also works.
3. **Two features with the same information:** The model assumes that features are independent within a class. A duplicated feature is counted twice, so the posterior moves too close to 0 or 1. The predicted label is often still right, but the probabilities are poorly calibrated. Remove duplicates, or calibrate on held-out data. A full covariance matrix is another option, and it needs more data.
4. **Straight boundary and logistic regression:** The squared terms cancel when both classes have the same variance for each feature. The log odds are then linear in $x$, and this is the same form as logistic regression. Naive Bayes estimates the means and variances first, while logistic regression fits the weights directly. Naive Bayes can do better on little data, and logistic regression usually does better when the independence assumption is wrong and data is plentiful. With different variances the boundary is quadratic.
5. **New rows without the old ones:** Keep the count $n$, the mean $\mu$ and the sum of squared deviations $M$ for each class and feature. For a new value $x$, increase $n$, set $\delta = x - \mu$, add $\delta / n$ to $\mu$, and add $\delta (x - \mu)$ to $M$ with the new $\mu$. The variance is $M / n$. Two partial results also combine, so the work can be split across machines. The merged sum is $M_a + M_b + (\mu_b - \mu_a)^2 n_a n_b / (n_a + n_b)$.
6. **Missing values:** At prediction time, leave out the term of the missing feature. This is exact under the model, because the density of one independent feature integrates to 1. During training, compute each mean and variance from the rows that have the value, and keep a count per class and feature. This assumes that being missing does not depend on the class. If it does, add a feature that says whether the value is missing.
7. **Word counts:** Use the multinomial likelihood. The score is $\log P(c) + \sum_w \mathrm{count}_w \log \theta_{cw}$, with $\theta_{cw} = \frac{N_{cw} + \alpha}{N_c + \alpha V}$. Here $N_{cw}$ is the count of word $w$ in class $c$, $N_c$ is the total word count of the class, and $V$ is the vocabulary size. For features that only say whether a word is present, use the Bernoulli likelihood, which also scores the absent words.

**Pitfalls:**

- Multiplying densities works on a tiny example and fails with many features. Taking the logarithm of the finished product is too late.
- Taking `math.log(gaussian_density(...))` fails as well, because one far value gives a density of 0. Write out the logarithm of the formula.
- A density is not a probability. It can be larger than 1, so a positive score is not a bug.
- The factor $\frac{1}{\sqrt{2 \pi \sigma^2}}$ matters when the variances differ between classes. Only the $2 \pi$ part is the same for every class.
- `statistics.variance` divides by $n_c - 1$, while `statistics.pvariance` and the default of `np.var` divide by $n_c$. Check which one the formulas use.
- A rounded mean can give a constant feature a small false variance. Six copies of a value near $1.2 \cdot 10^{13}$ can give $4 \cdot 10^{-6}$, which is above the floor. The code therefore returns 0 when the smallest and largest values are equal.
- In the categorical version, $K_j$ counts the values in the whole table, and not only those in one class.
- The rows of a class with one member have variance 0 in every feature, so the floor is needed even on clean data.

**How to say it in the interview:**

The reported round is an online assessment, so use these steps as a plan there. They also work as a spoken answer.

1. "I will check the NumPy rule, the variance divisor and the zero variance rule first."
2. "Training only needs three things per class: the prior, the mean and the variance of each feature."
3. "I will add logarithms, because a product of many densities underflows. The logarithm keeps the order of the classes."
4. "The prediction is the class with the largest sum. I do not need the denominator for that."
5. "I will test two well-separated classes by hand, then a constant feature, and then a tie."
6. "Training is $O(n d)$, and each query is $O(C d)$."
