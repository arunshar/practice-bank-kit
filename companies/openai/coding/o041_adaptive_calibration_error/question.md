# o041: Model calibration, with loss bounds and Adaptive Calibration Error

**Kind:** coding. **Topic:** evaluation and experiment design. **Roles:** RS. **Level:** not shown. **Round:** not shown. **Reported month:** not shown. **Mentions:** 1 (single report).

**Source:** a reported OpenAI interview (month not shown). Only a short summary card was available, and its last sentence was cut off. The card gives the tasks but no signatures, no examples and no ACE formula. The formula below is the standard form from the calibration literature. The function names and all examples are ours.

## Problem

A classifier assigns each MNIST image to one of $K = 10$ digits. For each image it outputs ten probabilities that add up to 1. The predicted class is the one with the largest probability.

**Part 1, loss bounds:** The loss of one example is the cross-entropy $-\ln p_y$, where $p_y$ is the probability of the true class. Give the lower and upper bounds of this loss for an example that the model predicts correctly. Then give both bounds for an example that the model predicts wrongly. Implement `loss_bounds(num_classes, correct)`, which returns the pair for any number of classes, and `cross_entropy(row, label)`, which returns the loss.

**Part 2, ACE:** Implement `adaptive_calibration_error(probs, labels, num_bins)`. NumPy is optional. The metric is defined as follows.

1. Take one class $k$. Order all $N$ examples by their probability for class $k$.
2. Cut this order into $R$ consecutive bins that hold equal numbers of examples, as nearly as possible.
3. In each bin, compute the mean probability for class $k$, called the confidence. Also compute the fraction of examples whose true label is $k$, called the hit rate.
4. The gap of a bin is the absolute difference between its hit rate and its confidence.
5. ACE is the plain mean of the gaps over all bins and all classes.

$$\text{ACE} = \frac{1}{K R} \sum_{k=1}^{K} \sum_{r=1}^{R} \left| \text{hit}(r, k) - \text{conf}(r, k) \right|$$

Also implement `reliability_bins(confidences, hits, num_bins)`, which returns the bins of one class.

**Part 3, tests:** Write test cases for the metric.

## Examples

All of these examples are ours, because the source gave none. They use two classes to keep the numbers small.

| Image | P(class 0) | P(class 1) | True label |
|---|---|---|---|
| 0 | 0.9 | 0.1 | 0 |
| 1 | 0.8 | 0.2 | 1 |
| 2 | 0.3 | 0.7 | 1 |
| 3 | 0.1 | 0.9 | 0 |

| Call | Result |
|---|---|
| ACE with 1 bin | 0.025 |
| ACE with 2 bins | 0.325 |
| ACE with 4 bins | 0.525 |
| ACE with 10 bins | 0.525, because only 4 bins can be filled |

For 2 bins and class 0, the low bin holds 0.1 (hit) and 0.3 (miss). Its confidence is 0.2, its hit rate is 0.5 and its gap is 0.3. The high bin holds 0.8 (miss) and 0.9 (hit). Its confidence is 0.85, its hit rate is 0.5 and its gap is 0.35. The mean for class 0 is 0.325, and class 1 gives the same value.

A second example has ten images with the row `[0.1] * 10` and the labels 0 to 9. ACE is 0 with 1 bin and 0.18 with 10 bins.

## Constraints

- The source states no size limits. Aim for the 10,000 MNIST test images, 10 classes and a few hundred bins.
- `probs` has $N \ge 1$ rows and $K \ge 2$ columns. Labels are integers from 0 to $K - 1$.
- `num_bins` is at least 1 and may exceed $N$.
- Invalid input raises `ValueError`. Text such as `"0.5"` and booleans do not count as probabilities.

## Variants

The source lists none. These are ours, and they are all in `solution.py`.

- **Thresholded ACE:** Pass `threshold` to score only the probabilities strictly above it. A class with nothing left is skipped.
- **Top-label ACE:** `top_label_ace` scores only the predicted class of each row. The hit is "the prediction was correct".
- **ECE:** `expected_calibration_error` is the older metric with bins of equal width, weighted by bin size.
- **ACE against bin count:** `ace_curve` returns ACE for a list of bin counts, and `averaged_ace` returns the mean of that list.
- **Overlapping bins:** `sliding_window_ace` averages the gap over every window of neighbors.

## Follow-ups

From the source:

1. Why is the ACE curve jagged, and how would you make it smoother, for example through the binning? The card is cut off after this point.

Ours:

2. Can the loss of one example tell you whether the prediction was correct?
3. Why choose ACE over ECE?
4. How large is ACE for a perfectly calibrated model?
5. The test accuracy stays flat while the test loss rises. What is happening, and how would you repair it?
6. How would you compute ACE on a data set that does not fit on one machine?

## Assumptions

- **Loss:** It is the cross-entropy with the natural log, a one-hot target and no label smoothing or clipping.
- **Meaning of a bound:** The bounds are the tightest ones. A value that is only approached still counts as a bound.
- **Tied prediction:** The bounds allow a tie for the largest probability to count as correct or as wrong. Code that needs one predicted class takes the lowest index.
- **Bin edges:** Bin $r$ (from 0) holds the ranks from $\lfloor rN/R \rfloor$ up to but not including $\lfloor (r+1)N/R \rfloor$.
- **More bins than examples:** The number of bins is cut to the number of examples, so no bin is empty.
- **Equal probabilities:** They keep their input order, and a tied group may be split between two bins.
- **Threshold:** A probability equal to the threshold is dropped. Each class then uses its own count for the bin edges, and the class scores are averaged with equal weight. When nothing is left at all, the function raises `ValueError`.
- **ECE edges:** A confidence on an inner edge joins the upper bin, and 1.0 joins the last bin. The bin index is the floor of the floating-point product of confidence and bin count.
- **Row sums:** A row must add up to 1 within 0.0001, which leaves room for float32 output. A single value may exceed 1 by at most 0.000001, and it is then read as 1.
- **The curve in the follow-up:** The card does not name its horizontal axis. We cover ACE against training step, ACE against bin count, and the reliability plot of hit rate against confidence.
