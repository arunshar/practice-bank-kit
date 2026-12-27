# m026: Implement attention, then discuss FlashAttention and linear attention

- **Kind:** coding
- **Topic:** attention and Transformers
- **Roles:** MLE, Research Scientist
- **Level:** L6 for the research scientist report, not stated for the other one
- **Round:** onsite coding, 45 minutes
- **Reported month:** Jun 2026 and Sep 2026
- **Mentions:** 2
- **Difficulty:** medium
- **Source:** a reported Meta interview (Jun 2026 and Sep 2026). The source gives a short requirements list and preparation notes. It has no test cases and no worked examples. The research scientist report only names the task. The source places this round in a loop that also has research design and ML foundations rounds.

## Problem

Write the standard attention computation of a Transformer in NumPy, without a built-in attention call. State the shape of every tensor as you go. Then give the time and the memory of your code. The source advises a simple version first, with batching, masking or several heads only when the interviewer asks for them.

**Part 1:** Write `attention(q, k, v, mask=None)`.

- `q` holds the queries and has shape `(..., Lq, d)`.
- `k` holds the keys and has shape `(..., Lk, d)`.
- `v` holds the values and has shape `(..., Lk, dv)`.
- `mask` is an optional boolean array of shape `(..., Lq, Lk)`. `True` means that the query may use the key.
- Return the pair `(output, weights)`. The output has shape `(..., Lq, dv)`, and the weights have shape `(..., Lq, Lk)`.

**Part 2:** Write the multi-head forward pass `multi_head_attention(x, w_q, w_k, w_v, w_o, num_heads, mask=None, context=None)`.

- `x` has shape `(B, L, D)`, for batch, tokens and model width. The result has the same shape.
- The four weights are the query, key, value and output projections. Each one has shape `(D, D)` and multiplies on the right, as in `x @ w_q`. There are no bias terms.
- `mask` works as in Part 1. `context` stays `None` in the base problem, and the variants explain it.
- Each head has width `D / num_heads`. Head 0 owns the first columns, head 1 the next ones, and so on.

After the code, the interviewer moves to spoken questions about FlashAttention and linear attention.

## Examples

The source supplies no examples. All the data below is mine.

**Part 1:**

| `q` | `k` | `v` | `mask` | `weights` | `output` |
|---|---|---|---|---|---|
| `[[0, 0]]` | `[[1, 2], [3, 4]]` | `[[2], [6]]` | none | `[[0.5, 0.5]]` | `[[4]]` |
| `[[2, 0, 0, 0]]` | `[[0, 0, 0, 0], [ln 3, 0, 0, 0]]` | `[[0], [4]]` | none | `[[0.25, 0.75]]` | `[[3]]` |
| 3 x 2 zeros | 3 x 2 zeros | `[[3], [5], [10]]` | lower triangle | `[[1, 0, 0], [1/2, 1/2, 0], [1/3, 1/3, 1/3]]` | `[[3], [4], [6]]` |

**Part 2:** Here `x = [[[1, 0], [0, 1]]]`, and all four weights are the 2 x 2 identity.

| `num_heads` | Output, rounded to 4 places |
|---|---|
| 1 | `[[[0.6698, 0.3302], [0.3302, 0.6698]]]` |
| 2 | `[[[0.7311, 0.5], [0.5, 0.7311]]]` |

## Constraints

- The source fixes no framework, no size limits and no mask rule. Its tags name both NumPy and PyTorch.
- `B`, `L`, `Lk`, `D`, `d` and `dv` are all at least 1.
- `num_heads` is positive and divides `D`.
- Inputs are finite real numbers. Scores near 1000 or -1000 must work.

## Variants

1. **Research scientist version (from the source):** One coding round holds both the multi-head forward pass and k-means. No test cases were given. The report states no duration, and it does not say whether the two spoken follow-ups were asked. Question m075 covers k-means.
2. **Cross-attention (the source says to ask about it, and the rule is mine):** Keys and values come from `context` with shape `(B, Lk, D)`. Queries still come from `x`.
3. **Bounded memory (mine, to put the FlashAttention talk into code):** Write `attention_bounded(q, k, v, query_rows, key_rows, mask=None)`. It returns the same output as `attention`, without the weights. At any moment it may hold scores for at most `query_rows` queries and `key_rows` keys per leading index.
4. **Without softmax (mine, to put the linear attention talk into code):** Write `softmax_free_attention(q, k, v, causal=False)`. Let $\phi(t) = t + 1$ for $t > 0$ and $\phi(t) = e^t$ for $t \le 0$, applied to each entry. The raw weight of query $i$ on key $j$ is $\phi(q_i) \cdot \phi(k_j)$. Divide by the sum of the raw weights over the keys in use, and return the weighted average of the values. With `causal=True`, query $i$ uses keys 0 to $i$. The code may not create any array of size `Lq` by `Lk`.

   | `q` | `k` | `v` | `causal` | Output |
   |---|---|---|---|---|
   | `[[0], [5]]` | `[[0], [2]]` | `[[4], [8]]` | false | `[[7], [7]]` |
   | `[[0], [5]]` | `[[0], [2]]` | `[[4], [8]]` | true | `[[4], [7]]` |

## Follow-ups

The first three come from the source:

1. What are the time and memory costs in terms of sequence length, width and number of heads?
2. What does FlashAttention change, and why is it called "flash"?
3. What does linear attention try to approximate or replace?

The next four are mine:

4. Why are the scores divided by the square root of the head width?
5. When would you pick FlashAttention, and when would you pick linear attention?
6. What changes at inference time, when tokens arrive one by one?
7. How does FlashAttention handle the backward pass?

## Assumptions

- **Framework:** I use NumPy with 64-bit floats. `solution.md` also shows a PyTorch version.
- **Mask meaning:** The mask is boolean, and `True` means that the query may use the key. A mask of another type raises `ValueError`, because a 0/1 mask and an additive mask are easy to confuse.
- **Mask shape:** In `attention` and `attention_bounded` the mask broadcasts to `(..., Lq, Lk)`. In `multi_head_attention` it has two axes `(L, Lk)` or three axes `(B, L, Lk)`, and all heads share it. An axis of size 1 broadcasts.
- **Row with no allowed key:** The weights are all zero and the output row is zero.
- **Blocked key:** A blocked key gets weight exactly 0, even when its score or value is huge.
- **Default mask:** Without a mask, each query uses every key. The code does not add a causal mask by itself.
- **Ties:** Equal scores get equal weights.
- **Zero-length input:** An empty axis raises `ValueError`.
- **Bad numbers:** NaN or infinity in an input raises `ValueError`. Complex numbers raise it too. A score that overflows a 64-bit float also raises it, even at a blocked pair. So does a projection, a final result or a softmax-free sum that overflows.
- **Shape errors:** Leading axes of `q`, `k` and `v` must match exactly. Any mismatch raises `ValueError`.
- **Head count and block sizes:** They must be positive integers. Zero, negative numbers, floats and booleans raise `ValueError`. A block size larger than the input is allowed.
- **Softmax-free underflow:** When all the raw weights of a query round to 0, the function raises `ValueError`. A causal call needs `Lq = Lk`.
- **Left out:** There is no dropout, no positional encoding, no layer norm and no bias.
