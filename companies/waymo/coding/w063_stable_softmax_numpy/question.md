# w063: Numerically stable softmax in NumPy

**Kind:** coding | **Topic:** ML coding from scratch | **Roles:** not stated (likely MLE) | **Level:** not stated | **Round:** not stated | **Reported month:** not stated | **Mentions:** 1 | **Source:** a title in the source, with no interview month or report attached

Only a title was available. It appears in a list of other Waymo problems. The task, the signature, the examples, the limits, the variants and the follow-ups below are this bank's standard form of the problem. None of them is reported.

## Problem

Write `softmax(x, axis=-1)` in NumPy.

It turns real scores into positive weights that sum to 1 along the chosen axis. The weight of a score is its exponential divided by the sum of the exponentials of all scores in the same slice:

$$p_i = \frac{e^{x_i}}{\sum_j e^{x_j}}$$

The result has the same shape as `x`. It must contain only finite numbers, even when the scores are very large and positive or very large and negative.

## Examples

The source shows no examples. All of these are mine, and the decimals are rounded.

| Call | Result |
|---|---|
| `softmax([0, 0])` | `[0.5, 0.5]` |
| `softmax([1000, 1000])` | `[0.5, 0.5]` |
| `softmax([1, 2, 3])` | `[0.090031, 0.244728, 0.665241]` |
| `softmax([-1000, -1001])` | `[0.731059, 0.268941]` |
| `softmax([[1, 2], [3, 3]], axis=0)` | `[[0.119203, 0.268941], [0.880797, 0.731059]]` |

## Constraints

The source states no limits. I chose these.

- `x` is an array or nested list of real numbers with one or more axes.
- `axis` is one integer, and negative values count from the end.
- Every score is finite. Its size can be as large as the largest 64-bit float.
- The function does not change `x`.

## Variants

1. **Log of the weights:** Write `log_softmax(x, axis=-1)`, which returns the natural logarithm of each weight. It must stay correct when a weight is too small to store as a float.
2. **Loss from raw scores:** Write `cross_entropy(logits, labels)`. `logits` has shape (n, c) and `labels` holds n class numbers from 0 to c - 1. Return the pair `(loss, grad)`. The loss is the mean of the negative log weight of the correct class. `grad` is the gradient of the loss for `logits`.
3. **Backward pass:** Write `softmax_backward(x, upstream, axis=-1)`. `upstream` has the shape of `x` and holds the gradient of some scalar loss for `softmax(x, axis)`. Return the gradient of that loss for `x`.

Examples for the variants, all mine:

| Call | Result |
|---|---|
| `log_softmax([0, 1000])` | `[-1000, 0]` |
| `cross_entropy([[0, 0]], [0])` | loss `0.693147`, grad `[[-0.5, 0.5]]` |
| `softmax_backward([0, 0], [1, 0])` | `[0.25, -0.25]` |

## Follow-ups

None are reported. These are the usual discussion points.

1. Why does the direct formula fail on large scores, and why is your fix exact in real arithmetic?
2. Why is `np.log(softmax(x))` a poor way to get the log weights?
3. What does `axis` change for a batch of shape (batch, classes)?
4. How would you add a temperature?
5. How would you hide some entries with a mask?
6. What changes in `float32` or `float16`?
7. What is the derivative of softmax, and do you need the full Jacobian matrix?

## Assumptions

- **Number type:** Integers and floats are accepted and converted to 64-bit floats. Results are 64-bit floats. Booleans, complex numbers and strings raise `ValueError`.
- **Non-finite scores:** NaN, positive infinity and negative infinity raise `ValueError`.
- **Shape:** A single number (no axes) raises `ValueError`.
- **Axis:** An axis outside the array, or one that is not an integer, raises `ValueError`.
- **Zero length:** A chosen axis of length 0 raises `ValueError`. An array of shape (0, 3) with `axis=-1` is valid and gives an empty (0, 3) result.
- **Ties:** Equal scores get equal weights.
- **Tiny weights:** A weight below the smallest float is returned as 0. The sum along the axis is 1 up to rounding.
- **Huge gaps:** If two scores differ by more than the largest float, the smaller one has weight 0 and log weight negative infinity.
- **Cross entropy inputs:** `logits` has two axes with n and c at least 1. `labels` has shape (n,) and integer type. A negative label or a label of c or more raises `ValueError`.
- **Backward inputs:** `upstream` must be finite and have exactly the shape of `x`.
