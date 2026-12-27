# i031: Naive Bayes from given formulas

**Metadata:** kind coding | topic ML coding from scratch | difficulty medium | roles ML intern | level intern | round online assessment on CodeSignal, 70 to 75 minutes | reported Jun and Oct 2026 (the months cover the whole assessment) | mentions 1

**Source:** a reported Pinterest interview (Oct 2026). Only a short summary was available. It says that the assessment gives formulas for the prior, the per-feature likelihood and the posterior argmax, that data is provided, and that one version is Gaussian. It shows no signature, no data and no example. The exact formulas, the interface, the examples and the limits below are mine.

**Assessment rules (from the source):** The questions change between sittings, and time is short, so get each task working before you polish one. One person moved on without a full solution to every task. The webcam stays on. Books and a second monitor are not allowed, but paper notes are.

## Problem

You receive a training table. Each row holds $d$ numeric features, and each row has one class label. Write a Gaussian Naive Bayes classifier from the formulas below, without a machine learning library. Use plain Python, because some sittings disable NumPy.

Let $n$ be the number of training rows and $n_c$ the number of rows with class $c$.

- **Prior:** $P(c) = n_c / n$.
- **Class statistics:** $\mu_{cj}$ is the mean of feature $j$ over the rows of class $c$. The variance is $\sigma^2_{cj} = \frac{1}{n_c} \sum_{i : y_i = c} (x_{ij} - \mu_{cj})^2$.
- **Likelihood of one feature:** $p(x_j \mid c) = \frac{1}{\sqrt{2 \pi \sigma^2_{cj}}} \exp\left(-\frac{(x_j - \mu_{cj})^2}{2 \sigma^2_{cj}}\right)$.
- **Posterior:** $P(c \mid x) = \frac{P(c) \prod_j p(x_j \mid c)}{\sum_{k} P(k) \prod_j p(x_j \mid k)}$.
- **Prediction:** $\hat{y} = \arg\max_c P(c \mid x)$.

Write these pieces:

- `class_priors(labels)` returns a dictionary from each class to its prior.
- `feature_statistics(rows, labels)` returns a dictionary from each class to a list of `(mean, variance)` pairs, one pair per feature.
- `gaussian_density(value, mean, variance)` returns the likelihood of one feature value.
- `GaussianNaiveBayes(min_variance=1e-9)` is the classifier. A class variance below `min_variance` is replaced by `min_variance`.
  - `fit(rows, labels)` learns from the training table and returns the model itself.
  - `posterior(row)` returns a dictionary from each class to $P(c \mid x)$.
  - `predict(rows)` returns one label for each row.

## Examples

All of these examples are mine, and you can check them by hand.

**Example 1 (balanced classes):**

```text
rows   = [[1], [3], [7], [9]]
labels = ["a", "a", "b", "b"]

class_priors       -> {"a": 0.5, "b": 0.5}
feature_statistics -> {"a": [(2, 1)], "b": [(8, 1)]}
predict([[4], [6]]) -> ["a", "b"]
posterior([4])      -> {"a": 0.997527, "b": 0.002473}   (rounded)
predict([[5]])      -> ["a"]    (an exact tie, and "a" came first in training)
```

**Example 2 (the prior moves the boundary):**

```text
rows   = [[1], [3], [1], [3], [5], [7]]
labels = ["a", "a", "a", "a", "b", "b"]

feature_statistics -> {"a": [(2, 1)], "b": [(6, 1)]}
posterior([4])     -> {"a": 0.666667, "b": 0.333333}   (rounded)
predict([[4.1], [4.2]]) -> ["a", "b"]
```

**Example 3 (the categorical variant, with `alpha = 1`):**

```text
rows   = [["sun", "hot"], ["sun", "mild"], ["rain", "mild"], ["rain", "mild"]]
labels = ["no", "no", "yes", "yes"]

posterior(["sun", "mild"]) -> {"no": 0.666667, "yes": 0.333333}   (rounded)
predict([["sun", "mild"]]) -> ["no"]
```

## Constraints

The source gives no limits. These are my choices.

- $1 \le n \le 10^5$ training rows, $1 \le d \le 2000$ features, and $n \cdot d \le 10^6$.
- There can be any number of classes from 1 to $n$.
- Every numeric feature is finite, with absolute value at most $10^{100}$.
- The answer must stay correct for a row with 2000 features.
- Use only the Python standard library. Plan for about 10 minutes.

## Variants

1. **Gaussian version (from the source):** The 70 minute ML intern sitting asked for it, after seven multiple-choice questions and two other coding problems. It is the base problem above.
2. **Version with an unnamed likelihood (from the source):** The source does not say which likelihood the other version uses. I chose categorical features as a likely reading. Write `CategoricalNaiveBayes(alpha=1.0)` with the same `fit`, `posterior` and `predict` methods. The likelihood is $P(x_j = v \mid c) = \frac{N_{cjv} + \alpha}{n_c + \alpha K_j}$. Here $N_{cjv}$ counts the rows of class $c$ whose feature $j$ equals $v$, and $K_j$ is the number of distinct values of feature $j$ in the whole training table.
3. **NumPy allowed (from the source):** Some sittings permit NumPy, and others disable it. Read the rule for each problem first.

## Follow-ups

The source lists no follow-up. These are likely ones that I wrote.

1. What goes wrong when a feature is constant inside one class?
2. How would you score a large batch quickly when NumPy is allowed?
3. What happens when two features carry the same information?
4. When does this model draw a straight decision boundary, and how does it relate to logistic regression?
5. How would you update the model when new rows arrive, without keeping the old rows?
6. How would you handle a missing feature value?
7. Which likelihood would you use for word counts?

## Assumptions

- **Variance divisor:** The variance divides by $n_c$, not by $n_c - 1$. A class with one row then has variance 0 and stays valid.
- **Small variance:** The source states no rule. The model uses `max(variance, min_variance)`, so a variance equal to `min_variance` is unchanged. `feature_statistics` returns the raw variance, which is exactly 0 for a feature that is constant inside the class. `min_variance` must lie between $10^{-12}$ and $10^{100}$.
- **Ties:** When the computed scores of two classes are exactly equal, the class that appeared first in the training labels wins. Dictionaries list the classes in that same order. No tolerance is used.
- **Smoothing:** The source states no rule. The categorical variant uses `alpha = 1` by default, and `alpha` must be positive and at most $10^{100}$.
- **Unseen category:** A value that never appeared in that column during training is skipped for every class. A value that appeared only in another class still counts, with $N_{cjv} = 0$.
- **Labels:** A label is an `int` or a `str`. Zero and negative integers are ordinary labels. Any other type, including `bool` and `float`, raises `ValueError`. Category values follow the same rule.
- **Bad tables:** An empty table, rows of different lengths, rows with no feature, a count mismatch between rows and labels, and a number outside the limits all raise `ValueError`.
- **Bad calls:** Calling `posterior` or `predict` before `fit`, or with the wrong number of features, raises `ValueError`. `gaussian_density` raises `ValueError` when the variance is not positive.
- **Empty batch:** `predict([])` returns `[]` on a fitted model.
- **Refit:** A second `fit` replaces everything from the first. A `fit` that raises leaves the earlier model unchanged.
