# Split conformal intervals for tram arrival times

Author: Arun Sharma

A transit agency predicts how many minutes a tram needs to reach its next stop. A second model gives each prediction a positive difficulty value, which is larger at busy times. Riders want a range of minutes, and the agency wants that range to be right at a promised rate. You will build the range from past errors, without assuming any shape for the error distribution.

## Task

Write these two functions with the Python standard library.

```python
def conformal_rank(n, alpha):
    ...

def split_conformal(cal_true, cal_pred, cal_scale, new_pred, new_scale, alpha):
    ...
```

**`conformal_rank`:** The input `n` is a non-negative integer. The input `alpha` is a `fractions.Fraction` strictly between 0 and 1, and it is the allowed miss rate. Return the exact integer `ceil((n + 1) * (1 - alpha))`. Raise `ValueError` if `alpha` is not strictly between 0 and 1.

**`split_conformal`:** The three calibration lists have the same length `n`. The two lists for new trams have the same length `m`. All scales are positive. Neither prediction model saw the calibration trams during training.

1. The score of calibration tram `i` is `abs(cal_true[i] - cal_pred[i]) / cal_scale[i]`.
2. Let `k = conformal_rank(n, alpha)`. The threshold `q` is the `k`-th smallest score, where counting starts at 1 and repeated scores count separately. If `k > n`, then `q` is infinity.
3. The interval of new tram `j` is `(new_pred[j] - q * new_scale[j], new_pred[j] + q * new_scale[j])`.

**Output:** Return a list of `m` pairs in the input order. Raise `ValueError` if list lengths do not match or if a scale is not positive.

## Constraints

- `0 <= n <= 200,000` and `0 <= m <= 200,000`.
- Values may be `int`, `float` or `Fraction`. With `Fraction` input, every finite result must be exact.
- The rank must be exact. Do not compute it with floating-point numbers.

## Examples

All examples use this calibration set.

```text
cal_true  = [10, 12, 9, 15]
cal_pred  = [11, 12, 12, 10]
cal_scale = [1, 2, 1, 2]
scores    = [1, 0, 3, 2.5]
```

**Example 1:** `alpha = 2/5`, `new_pred = [20, 7]`, `new_scale = [2, 1]`. The rank is `ceil(5 * 3/5) = 3`, so `q = 2.5`. The result is `[(15, 25), (4.5, 9.5)]`.

**Example 2:** `alpha = 1/10` with the same new trams. The rank is `ceil(4.5) = 5`, which is larger than 4. Every interval is `(-inf, inf)`.

**Example 3:** `conformal_rank(9, Fraction(1, 10)) = 9`, and `conformal_rank(8, Fraction(1, 10)) = 9`. Nine calibration trams are therefore the fewest that give a finite interval at a miss rate of 10%.

## Follow-ups

1. Why does the rank use `n + 1` when there are only `n` scores?
2. What exactly does the promise cover, and what does it leave out?
3. How would you give the promise separately for each tram line?
4. The error pattern changes after a timetable change. What would you do?
