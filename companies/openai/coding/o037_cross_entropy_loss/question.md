# o037: Cross-entropy loss with masking and label smoothing

- **Kind:** coding
- **Topic:** ML coding from scratch
- **Roles:** Machine learning engineer, research engineer
- **Level:** not stated
- **Round:** not stated, 60 minutes
- **Reported month:** not shown
- **Mentions:** 1 linked discussion
- **Difficulty and frequency:** medium, single report
- **Source:** a reported OpenAI interview (month not shown)

**What the source gave:** Only a one-sentence summary and its tags were available. The summary names four things: a cross-entropy loss written from NumPy starter code, masking, label smoothing, and a discussion of the ML ideas and KL divergence. One tag is numerical stability. The starter code was not shown. The signatures, examples and edge rules below were written for this bank.

## Problem

A classifier or language model gives $K$ real scores, called logits, at each position. Softmax turns the scores $z_1, \dots, z_K$ into probabilities:

$$p_c = \frac{e^{z_c}}{\sum_j e^{z_j}}$$

The cross-entropy of a target distribution $q$ is $-\sum_c q_c \ln p_c$. With one correct class $t$, this is $-\ln p_t$. Use NumPy.

**Part 1, the loss:** Write this function. `logits` has shape `(..., K)` and `targets` holds integer class ids with shape `(...)`. Ignore `mask` and smoothing at first. The answer must stay accurate for very large or very negative logits.

```python
def cross_entropy(logits, targets, mask=None, label_smoothing=0.0,
                  smoothing_mode="all", reduction="mean"):
```

The value `"mean"` averages over positions, `"sum"` adds them, and `"none"` returns one loss per position.

**Part 2, masking:** Support `mask`, which has the shape of `targets`. An entry of 1 counts the position and 0 leaves it out, as with padding tokens. Also write `mask_from_ignore_index(targets, ignore_index=-100)`, for data that marks skipped positions with a special label.

**Part 3, label smoothing:** Replace the one-hot target by a softer one. With `label_smoothing` equal to $\varepsilon$, mode `"all"` keeps $1 - \varepsilon$ on the target and then shares $\varepsilon$ equally among all $K$ classes. Write `smoothed_targets(targets, num_classes, label_smoothing=0.0, smoothing_mode="all")`, which returns the target distributions, and support the same options in `cross_entropy`.

**Part 4, KL divergence:** Write `entropy(probs)` and `kl_divergence(target_probs, logits)`, one value per position. Use them to show how the cross-entropy, the entropy of the target and the KL divergence are related.

## Examples

All of these examples are mine, because the source gave none. Values are rounded.

| Logits | Targets | Options | Mean loss |
|---|---|---|---|
| `[[0, 0]]` | `[0]` | none | 0.693147 |
| `[[0, ln 3]]` | `[1]` | none | 0.287682 |
| `[[0, 0], [0, ln 3]]` | `[0, 1]` | none | 0.490415 |
| `[[1000, 0]]` | `[1]` | none | 1000 |
| `[[0, -40]]` | `[0]` | none | 4.248354e-18 |
| `[[0, 0], [0, ln 3], [9, 0]]` | `[0, 1, 1]` | `mask=[1, 1, 0]` | 0.490415 |
| `[[0, ln 3]]` | `[1]` | `label_smoothing=0.2` | 0.397543 |
| `[[0, ln 3]]` | `[1]` | `label_smoothing=0.2, smoothing_mode="others"` | 0.507405 |

For the seventh row, the target distribution is `[0.1, 0.9]`. Its entropy is 0.325083 and its KL divergence from the model is 0.072460.

## Constraints

- The source states no limits on size or value.
- Finite logits may take any float64 value.
- Computation is in float64, and results are in nats.
- Do not loop over positions in Python.
- The tests use a relative tolerance of 1e-11 against a high-precision reference.

## Variants

The source reports no separate variants. This bank adds one.

- **Smoothing over the other classes:** Mode `"others"` keeps $1 - \varepsilon$ on the target and shares $\varepsilon$ equally among the other $K - 1$ classes. Support both modes, and say how they are related.

## Follow-ups

The source mentions only a discussion of the ML concepts and of KL divergence. The first question comes from that sentence, and the rest are mine.

1. How is cross-entropy related to KL divergence, and why can training use either one?
2. Why is cross-entropy a natural loss for a classifier?
3. What does label smoothing do to the best logits, and when can it hurt?
4. What is the gradient with respect to the logits? Write `cross_entropy_gradient`, which takes the same inputs and returns the gradient of the mean loss.
5. The batch is split across several devices or micro-batches. How do you get the right mean when each part has a different number of counted positions?
6. How do you save memory when $K$ is a vocabulary of 100,000 or more?
7. How do you check at the start of training that the loss is sensible?

## Assumptions

- **Class axis:** The classes are on the last axis, and $K \ge 1$. A single vector of logits with a scalar target is allowed.
- **Mask meaning:** 1 or `True` counts the position. Any entry other than 0 or 1 raises `ValueError`, as does a mask of the wrong shape.
- **Mean:** The mean divides by the number of counted positions, not by the batch size.
- **Nothing counted:** When every position is masked, or there are no positions, the mean and the sum are `0.0` and the gradient is all zeros. PyTorch returns nan for the mean here, so confirm this choice.
- **Left-out positions:** Their logits may hold nan or infinity and their labels may be any filler value. Nothing there is checked or used. With `"none"`, they report `0.0`.
- **Counted positions:** Their logits must be finite, and their labels must be integers from 0 to $K - 1$. A negative label raises `ValueError`. Boolean and float labels are rejected.
- **Smoothing range:** $\varepsilon$ lies in $[0, 1]$, with both ends allowed. Mode `"all"` is the default, which matches PyTorch. Mode `"others"` with $K = 1$ and $\varepsilon > 0$ raises `ValueError`, because no other class exists.
- **Zero weight:** A class with target probability 0 adds nothing, even when its model probability is so small that its logarithm is negative infinity.
- **Infinite loss:** The loss is `inf` when two logits differ by more than float64 can hold and the smaller one has target weight. With `"sum"`, a total beyond the float64 range is also `inf`.
- **Distributions:** `entropy` and `kl_divergence` need finite, non-negative rows that sum to 1 within 1e-6. Anything else raises `ValueError`.
- **Ties:** Equal largest logits need no special rule, because the loss does not depend on their order.
