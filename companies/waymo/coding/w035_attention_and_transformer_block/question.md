# w035: Scaled dot-product attention and a small transformer block

**Kind:** coding | **Topic:** ML coding from scratch | **Roles:** MLE | **Level:** not stated | **Round:** phone screen and onsite ML coding, 60 minutes | **Reported month:** May 2026 | **Mentions:** 1 (the source gave no separate count) | **Source:** a reported Waymo interview (May 2026)

Only a short summary was available. The source names this task as another question of the K-means round (w001). It gives no signature, no example and no limits. The page also says that the recruiter sends reading material before the round, and that all five tasks of the round deserve the same preparation. The interface, the examples and the rules below are mine, and they follow the standard form of the problem.

## Problem

Write scaled dot-product attention by hand in NumPy. Each query row is compared with every key row, and each comparison gives a score. The score is the dot product divided by the square root of the number of query features. Each query then turns its scores into weights with a softmax, and its output row is the weighted sum of the value rows.

```python
softmax(scores, mask=None) -> weights
attention(query, key, value, mask=None) -> (output, weights)
```

- `query` has shape (..., q, d), `key` has shape (..., k, d) and `value` has shape (..., k, v). The leading axes hold batches and are the same for all three.
- `output` has shape (..., q, v) and `weights` has shape (..., q, k).
- `softmax` works over the last axis of an array with one or more axes.
- `mask` is explained in follow-up 1. The first version can ignore it.

## Examples

The source shows no example. All of these are mine.

**Example 1:** `query = [[1, 0]]`, `key = [[1, 0], [0, 1]]`, `value = [[10, 0], [0, 10]]`. The weights are about `[[0.66976, 0.33024]]` and the output is about `[[6.6976, 3.3024]]`.

**Example 2:** The same arrays with `mask = [[False, True]]` give the weights `[[0, 1]]` and the output `[[0, 10]]`.

**Example 3:** `query = [[7, -2]]`, four equal key rows `[1, 1]`, and `value = [[1], [2], [3], [6]]`. The weights are all 0.25 and the output is `[[3]]`.

**Example 4 (several heads, follow-up 2):** `x = [[1, 0], [0, 1]]` and all four matrices are the 2 by 2 identity. One head gives about `[[0.66976, 0.33024], [0.33024, 0.66976]]`. Two heads give about `[[0.73106, 0.5], [0.5, 0.73106]]`.

**Example 5 (the block, variant 1):** `x = [[1, 3], [8, 2]]`, every matrix and bias is zero, each norm scale is 1 and each norm shift is 0. The default block returns `x`. With `norm_first=False` it returns about `[[-1, 1], [1, -1]]`.

## Constraints

- The source states no limits on any size.
- The source suggests a target below 20 minutes for attention with a mask and several heads.
- Scores as large as 1,000,000 in size must still give finite results.
- The tests check results. They do not detect Python loops, so check your own code for loops over tokens, heads or batches.

## Variants

1. **A small transformer block:** The source names this larger form. Write the three functions below. The block uses self-attention with several heads, so finish follow-up 2 first.

   ```python
   layer_norm(x, scale, shift, eps=1e-5) -> array shaped like x
   feed_forward(x, params) -> array shaped like x
   transformer_block(x, params, num_heads, mask=None, norm_first=True) -> array shaped like x
   ```

   - `layer_norm` subtracts the mean of the last axis and divides by $\sqrt{\mathrm{var} + \mathrm{eps}}$. The variance divides by d. It then multiplies by `scale` and adds `shift`, which both have shape (d,).
   - `feed_forward` returns `max(0, x @ ff_in + ff_in_bias) @ ff_out + ff_out_bias`. The shapes are (d, f), (f,), (f, d) and (d,).
   - With `norm_first=True`, the block computes `y = x + attend(norm1(x))` and returns `y + feed_forward(norm2(y))`.
   - With `norm_first=False`, it computes `y = norm1(x + attend(x))` and returns `norm2(y + feed_forward(y))`.
   - `params` is a dict with the keys `w_q`, `w_k`, `w_v`, `w_o`, `ff_in`, `ff_in_bias`, `ff_out`, `ff_out_bias`, `norm1_scale`, `norm1_shift`, `norm2_scale` and `norm2_shift`.
2. **The same attention written a second way:** Write `attention_second_way(query, key, value, mask=None)` with the contract of `attention` and different array operations. The source says that interviewers in this round often ask for a second form, and it names `einsum` as a tool to review.

## Follow-ups

The source names the first two. The others are mine.

1. **Masking:** Add a boolean `mask` that broadcasts to the shape of `weights`. True means that the query may attend to the key. Also write two mask builders.
   - `causal_mask(length)` returns a (length, length) mask in which row i may attend to columns 0 to i.
   - `padding_mask(lengths, max_length)` returns a (batch, 1, max_length) mask that is True on the first `lengths[b]` positions of sequence b.
2. **Several heads:** Write `multi_head_attention(x, params, num_heads, mask=None, context=None) -> (output, weights)`.
   - `x` has shape (..., t, d). The (d, d) matrices `w_q`, `w_k`, `w_v` and `w_o` multiply rows from the right, as in `x @ w_q`.
   - The d projected features split into `num_heads` equal consecutive groups, and each group runs attention on its own. The group outputs are joined in the same order and multiplied by `w_o`.
   - Queries come from `x`. Keys and values come from `context`, shaped (..., s, d), or from `x` when it is None.
   - `output` has shape (..., t, d) and `weights` has shape (..., num_heads, t, s). The mask broadcasts to (..., t, s), and every head uses the same mask.
3. Why are the scores divided by the square root of d?
4. What do time and memory cost for a long sequence, and what can you do about it?
5. How would you generate tokens one at a time without repeating work?
6. How do the two norm placements differ in training?
7. How would you write this in PyTorch, and how would you test it?

## Assumptions

The source leaves these points open. Each line states the choice that the tests use.

- **Library:** NumPy is allowed. The source tags the round with both NumPy and PyTorch.
- **Mask type:** Only boolean masks are accepted. An integer or float mask raises ValueError, because its meaning is unclear.
- **Mask shape:** A mask may broadcast up to the needed shape. A mask that would add an axis to the result raises ValueError.
- **Nothing allowed:** When a query may attend to no key, its weights and its output row are all zeros.
- **Bias:** The four attention matrices have no bias. The two feed-forward maps have one.
- **Left out:** There is no dropout, position encoding, training step or parameter initialization.
- **Scale with heads:** Each head divides by the square root of its own feature count, d / num_heads.
- **Lengths:** A padding length may be 0 or `max_length`. Anything outside that range raises ValueError.
- **Integers:** `num_heads`, `length` and `max_length` are integers of at least 1, and a bool is refused. `num_heads` must divide d.
- **Bad input:** ValueError is raised for an empty axis, NaN or infinity, shapes that do not fit, a missing parameter, a parameter with the wrong shape, and an `eps` that is not positive.
- **Precision:** Results are float64, and the tests allow a small tolerance. The inputs are never changed.
