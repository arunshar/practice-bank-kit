# c030: Variance-like formula, then streaming and distributed versions

**Kind:** coding | **Topic:** ML coding from scratch | **Roles:** SWE intern | **Level:** intern (Master's) | **Round:** two back-to-back video rounds of 45 minutes, with no online assessment | **Reported month:** Sep 2026 (interviews in Jan to Mar 2026) | **Mentions:** 1

**Source:** a reported Citadel interview (Sep 2026). Only a short summary was available. It does not give the exact formula, so this bank uses variance itself as the stand-in.

**Format:** Each round had an introduction, a resume discussion, a coding exercise and time for the candidate's questions. A built-in AI tool was provided and allowed. The report rates the problem as not very hard but says that details matter.

## Problem

You receive a mathematical formula that is close to a variance. Implement it in plain Python, without NumPy, pandas or any other external library. For $n$ values with mean $\mu$, this bank uses

$$\text{Var} = \frac{1}{n - d} \sum_{i=1}^{n} (x_i - \mu)^2.$$

The number $d$ is called `ddof`. It is 0 for the population variance and 1 for the sample variance.

**Part 1 (first round):** Write `variance(values, ddof=0)` for a list that fits in memory.

**Part 2 (second round):** The values now arrive one at a time and never stop. Write a class `RunningVariance` with `add(value)`, `variance(ddof=0)` and the properties `count` and `mean`.

**Part 3 (second round):** The values are now split across several machines. Write `distributed_variance(partitions, ddof=0)`, which returns the variance of all values together. Each inner iterable is the data on one machine. This bank adds three calls to `RunningVariance` so that the parts can be checked:

- `merge(other)` includes every value that `other` has seen, and `other` does not change.
- `to_record()` returns the state as a short list of plain numbers that JSON can carry. You choose the numbers.
- `RunningVariance.from_record(record)` rebuilds the object from that list.

## Examples

The source shows no examples. All of these were written for this bank.

| Example | Input | Result |
|---|---|---|
| 1 | `variance([2, 4, 4, 4, 5, 5, 7, 9])` | 4, or 32/7 with `ddof=1` |
| 2 | `variance([1e9 + 4, 1e9 + 7, 1e9 + 13, 1e9 + 16])` | 22.5, or 30 with `ddof=1` |
| 3 | `add(2)`, `add(4)`, `add(4)` | the variance after each call is 0, 1, 8/9 |
| 4 | `distributed_variance([[2, 4, 4], [], [4, 5], [5, 7, 9]])` | 4, or 32/7 with `ddof=1` |

Examples 5 to 7 belong to the Variants section.

| Example | Input | Result |
|---|---|---|
| 5 | `variance_by_key([[("A", 1), ("B", 10), ("A", 3)], [], [("A", 5), ("C", 7)], [("B", 14)]])` | A 8/3, B 4, C 0 |
| 6 | `weighted_variance([1, 3], [1, 3])` | 0.75 |
| 7 | `SlidingVariance(3)`, then add 1, 2, 3, 10 | the variance after each call is 0, 1/4, 2/3, 38/3 |

## Constraints

- The source gives no limits. The limits below are choices of this bank.
- Use the Python standard library only, and do not call the `statistics` module.
- The list in Part 1 can hold up to about $10^7$ values.
- In Part 2, the state must not grow with the number of values.
- In Part 3, no machine may send its raw values.
- The answer must have a relative error of at most $10^{-6}$, even when the values are near $10^9$ and their standard deviation is only 1.

## Variants

The source shows no variants. These were written for this bank, and all three are part of the tests.

- **Variance per key:** Write `variance_by_key(splits, ddof=0)`. Each split is a list of `(key, value)` pairs on one machine, for example a ticker and a return. Return a dictionary from each key to its variance.
- **Weighted variance:** Write `weighted_variance(values, weights)`. The mean is $\mu_w = \sum w_i x_i / \sum w_i$, and the result is $\sum w_i (x_i - \mu_w)^2 / \sum w_i$.
- **Recent values only:** Write a class `SlidingVariance(window)` with `add`, `count`, `mean` and `variance(ddof=0)`. It covers only the last `window` values. A very large old value must not spoil later answers after it leaves the window.

## Follow-ups

The first four come from the source, which names only the topic of each one.

1. Make it work for streaming data.
2. Make it work in a distributed setting.
3. Explain the MapReduce concepts behind the distributed version. The source does not list the exact questions.
4. If you used the AI tool, explain why you made each choice in the code.

The rest were written for this bank.

5. Why can you not average the variances of the machines?
6. A machine fails and its task runs twice. How do you avoid counting its values twice?
7. Two runs over the same data differ in the last digits. Why, and how would you fix it?
8. The interviewer changes the formula to a covariance or to a third moment. What changes?
9. Recent values should count more than old ones, with no hard cutoff. What do you do?

## Assumptions

- **Formula:** The reported formula is unknown. Variance is the stand-in, and `ddof` selects the population or the sample version. The default is the population version.
- **Allowed `ddof`:** Only the integers 0 and 1 are valid. Anything else, including `True`, raises `ValueError`.
- **Too few values:** The count must be greater than `ddof`, otherwise `ValueError` is raised. One value has population variance 0, and its sample variance is undefined. The mean of zero values also raises `ValueError`.
- **Values:** A value is an `int` or a `float`, and it is converted to a float. NaN, infinity, booleans, strings and magnitudes above $10^{100}$ raise `ValueError`. A magnitude of exactly $10^{100}$ is valid.
- **Tiny differences:** Differences below about $10^{-150}$ may count as 0, because their squares are too small for a float.
- **Failed calls:** An `add` that raises leaves the state unchanged.
- **Input reading:** Every iterable may be a generator that can be read only once.
- **Empty partitions:** An empty partition is valid and has no effect. If all partitions are empty, `ValueError` is raised.
- **Merging with itself:** `state.merge(state)` counts every value twice.
- **Bad records:** `from_record` raises `ValueError` for a list that is clearly not a record, such as an empty list, a list of NaN, or one value with a spread above 0. It cannot detect every false record.
- **Keys:** A key is any hashable value. A key with too few values for `ddof` maps to `None`, so one rare key does not fail the whole job. No pairs at all give an empty dictionary.
- **Weights:** A weight is 0 or lies between $10^{-100}$ and $10^{100}$. A pair with weight 0 has no effect. A negative weight, a total weight of 0, or lists of different lengths raise `ValueError`.
- **Window:** The window is an integer of at least 1. Until it is full, the result covers all values so far. When it is full, the next `add` drops exactly the oldest value.
