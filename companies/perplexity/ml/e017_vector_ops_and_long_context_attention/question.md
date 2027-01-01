# e017: Map-reduce vector operations and attention over long contexts

- **Kind:** ml-fundamentals
- **Topic:** attention and Transformers
- **Roles:** MLE, Infra Eng (deep learning roles)
- **Level:** not stated
- **Round:** technical screen, 45 minutes
- **Reported month:** not shown
- **Mentions:** 1 (a single report)
- **Difficulty:** untagged
- **Source:** a reported Perplexity interview (month not shown). Only a one-sentence summary was available. It names the topics and gives no task text, signatures or examples. Everything marked "added" below was written for this bank.

## Problem

The screen is for deep learning roles, and it has two themes.

**Theme 1, vector operations (reported):** Compute vector operations in a map-reduce style. The vectors are too long for one machine, so each worker holds one shard.

The report does not name the operations. Prepare these (added):

1. Compute the dot product of two vectors.
2. Compute the L2 norm of a vector and the cosine similarity of two vectors.
3. Compute the mean and the variance of a vector.
4. Compute a scaled sum `alpha * x + y`.
5. Multiply a matrix by a vector.
6. Find the `k` largest entries.

For each one, say what a mapper emits, what the reducer combines and how many bytes cross the network.

**Theme 2, attention over a long context (reported):** The sequence is too long for the attention of one device, so the work runs in parallel over the context. The report names three pieces:

1. Split Q, K and V into segments.
2. Compute attention block by block.
3. Write a softmax that is numerically robust.

A concrete version to practice (added) is `blockwise_attention(q, k, v, query_rows, key_rows, causal=False)`.

- `q` has shape `(Lq, d)`, `k` has shape `(Lk, d)` and `v` has shape `(Lk, dv)`.
- The result has shape `(Lq, dv)`. It must match full scaled dot-product attention, up to rounding.
- The function may never hold scores for more than `query_rows` queries and `key_rows` keys at once.
- With `causal=True`, query `i` may use only keys `0` to `i`.

Then explain how the same computation runs on `P` devices when each one holds `1/P` of the tokens.

## Examples

The source shows no examples. All of these were added.

| Operation | Input | Result |
|---|---|---|
| Dot product, shards of 2 | `a = [1, 2, 3, 4]`, `b = [5, 6, 7, 8]` | `70` |
| L2 norm, shards of 1 | `[3e200, 4e200]` | `5e200` |
| Variance (divide by n), shards of 2 | `[1, 2, 3, 6]` | mean `3`, variance `3.5` |
| Softmax | `[1000, 1001]` | `[0.2689, 0.7311]` |
| Softmax | `[-1000, -1000]` | `[0.5, 0.5]` |

**Blockwise attention, one key per block:**

```
q = [[2, 0, 0, 0]]
k = [[0, 0, 0, 0], [ln 3, 0, 0, 0]]
v = [[0], [4]]
result = [[3]]
```

**Causal attention, with any block sizes:**

```
q = k = 3 x 2 zeros
v = [[3], [5], [10]]
result = [[3], [4], [6]]
```

## Constraints

- The source gives no limits, language or framework.
- The added version uses finite real inputs, and all dimensions are at least 1.
- Scores near 1000 or -1000 must work.
- The answer must be exact attention. An approximation is a separate discussion.

## Variants

The source has no variants. These were added:

1. **Sparse vectors:** Each vector is a set of `(index, value)` pairs, and the two vectors are sharded differently. Compute the dot product.
2. **Distributed softmax:** One score vector is sharded over `P` workers. Each worker must return its own part of the global softmax.
3. **Decode step:** The KV cache is sharded over `P` devices, and one new query arrives. Compute its attention output with little traffic.
4. **Multiple heads:** Extend the block computation to `h` heads.

## Follow-ups

The source has no follow-ups. These were added:

1. Why is it wrong to run softmax inside each key block and average the results?
2. What makes your softmax safe for large scores, and why does that step leave the result unchanged?
3. Does the block size change the result?
4. How much memory and traffic does each device need?
5. When can communication hide behind computation?
6. How does a causal mask unbalance the devices, and how do you fix it?
7. How does this relate to FlashAttention?
8. What changes for the backward pass?
9. When would you use an approximation?

## Assumptions

- **Which vector operations:** The report does not name them. I prepare the six operations listed above, because they cover the common patterns: a sum, a merged summary, a top-k merge and a map with no reduce.
- **Code or discussion:** The report does not say. I prepare to explain each idea aloud and to write short NumPy code for softmax and blockwise attention.
- **"Context parallelization":** I read this as splitting the sequence dimension across devices, which is also called sequence or context parallelism.
- **"Robust softmax":** I read this as safe against overflow, underflow and masked entries, both in one vector and across blocks.
- **Exactness:** I assume that blockwise attention must equal full attention up to rounding.
- **Masking:** The report does not mention it. I start without a mask and offer the causal mask as an extension.
- **Heads:** The report does not mention them. I use one head first, because heads are independent.
- **A query with no allowed key:** I return a row of zeros and say so aloud.
- **Missing tag:** The source shows four tags and one more whose text is unknown.
