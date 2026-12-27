# a120: Write the InfoNCE loss

**Metadata:** kind coding | topic ML coding from scratch | roles RS, MLE | level Applied Scientist intern | round phone screen, about 30 minutes, next to concept questions on Transformers, Adam and RoPE | reported month untagged | mentions 1 | difficulty medium

**Source:** a reported Amazon interview (month untagged). Only a two-sentence summary was available. It names the loss, the inputs, PyTorch and the round. The interface, definition details, examples, limits, variants and follow-ups below were added for this bank.

## Problem

You train an encoder so that matching pairs end up close together and other pairs end up far apart. A batch gives you two matrices with $N$ rows and $d$ columns each:

- `queries`, where row $i$ is the embedding of query $i$.
- `keys`, where row $i$ is the embedding of the key that matches query $i$. This key is the positive of query $i$. The other $N-1$ keys are its negatives.

The score of a query and a key is their cosine similarity divided by a temperature. The loss of query $i$ is the negative natural log of a share. The share is $e$ raised to the score of the positive, divided by the sum of $e$ raised to the score of every key in the batch, with the positive included. The batch loss is the mean over all queries.

Write `info_nce_loss(queries, keys, temperature=0.07, normalize=True)` by hand and return the batch loss as a float. When `normalize` is false, use the plain dot product in place of the cosine similarity.

The reported interview used PyTorch. This bank tests the same math in plain Python, where a matrix is a list of rows. Do not call a ready-made loss function in either version.

## Examples

The source shows no examples. All six were added for this bank, and the decimals are rounded.

**Example 1:** Every query equals its own key.

```
queries = [[1, 0], [0, 1]]
keys    = [[1, 0], [0, 1]]
temperature = 1.0
loss = 0.313262
```

**Example 2:** Every query equals the wrong key.

```
queries = [[1, 0], [0, 1]]
keys    = [[0, 1], [1, 0]]
temperature = 1.0
loss = 1.313262
```

**Example 3:** All eight rows are equal, so the loss cannot tell the keys apart.

```
queries = keys = [[2, 1], [2, 1], [2, 1], [2, 1]]
temperature = 0.07
loss = 1.386294
```

**Example 4:** The rows do not have length 1.

```
queries = [[3, 4], [1, 0]]
keys    = [[4, 3], [0, 2]]
temperature = 0.5
loss = 1.164897
```

**Example 5:** The scores are large.

```
queries = [[30, 0], [0, 30]]
keys    = [[0, 30], [30, 0]]
temperature = 1.0, normalize = False
loss = 900.0
```

**Example 6:** The rows are those of Example 1 and `temperature = 0.02`. The loss is about `1.92875e-22`, and it must not be rounded to 0.

## Constraints

The source gives no limits. These were chosen for this bank:

- Use only the Python standard library.
- $N$ is between 1 and about 200, and $d$ is between 1 and about 200.
- The result must be correct for large scores, as in Example 5, and for very small losses, as in Example 6.
- Bad input raises `ValueError`. The Assumptions list gives the exact rules.

## Variants

The source shows no variants. These were added for this bank, and `solution.py` implements all of them.

1. **Explicit labels:** Write `info_nce_with_labels(queries, keys, positive_indices, temperature, normalize)`. The number of keys may differ from the number of queries, and `positive_indices[i]` is the row of the positive of query $i$. For `queries = [[1, 0], [1, 0]]`, `keys = [[1, 0], [0, 1]]`, labels `[0, 0]` and temperature 1, the loss is 0.313262.
2. **Symmetric loss:** Write `symmetric_info_nce_loss(queries, keys, temperature, normalize)`. It averages the query-to-key loss and the key-to-query loss. The matrices of variant 1 at temperature 1 give 0.753204, while the one-way loss is 0.813262.
3. **Shared negatives:** Write `info_nce_with_negative_pool(queries, positives, negatives, temperature, normalize)`. Query $i$ is compared with its own positive and with every row of `negatives`. For `[[1, 0]]`, `[[1, 0]]` and `[[0, 1], [0, 1]]` at temperature 1, the loss is 0.551445.
4. **Two views in one pool:** Write `nt_xent_loss(first_views, second_views, temperature)`. All $2N$ rows act as queries. The positive of a row is the other view of the same item, and every remaining row except the row itself is a negative. With both views equal to `[[1, 0], [0, 1]]` at temperature 1, the loss is 0.551445.
5. **Gradients:** Write `info_nce_gradients(queries, keys, temperature)`. It returns the gradients of the unnormalized base loss by the queries and by the keys.

## Follow-ups

The source shows no follow-ups. Questions 1 to 8 are likely ones, added for this bank. The summary says that the round also had concept questions on the topics of question 9, but it does not give their wording.

1. What does the temperature do, and what happens when it is too small or too large?
2. Why do you normalize the embeddings?
3. What loss do you expect from an untrained model, and how do you use that number?
4. What gradient reaches each score, and what does it say about hard negatives?
5. Why do large batches help, and what do you do when they do not fit on one GPU?
6. What is a false negative here, and how do you handle it?
7. How does the loss relate to mutual information?
8. What can go wrong with mixed precision?
9. Explain the Transformer, Adam and RoPE in about one minute each.

## Assumptions

- **Definition:** The loss of query $i$ is $-\log\left(e^{s_{ii}} / \sum_{j} e^{s_{ij}}\right)$, where $s_{ij}$ is the similarity divided by the temperature. The log is natural. The positive is part of the sum.
- **Reduction:** The result is the mean over the queries.
- **Default temperature:** It is 0.07, a common starting value. A temperature must be a finite number that fits in a float and is greater than zero, and anything else raises `ValueError`.
- **Normalization:** It is on by default. A row of zeros has no direction, so it raises `ValueError` when `normalize` is true. It is legal when `normalize` is false.
- **Ties:** A negative with the same score as the positive still counts as a negative. $N$ equal scores therefore give $\log N$.
- **Duplicate keys:** Two equal keys in a batch are still treated as different keys.
- **Batch of one:** There is no negative, so the loss is exactly 0.0 and every gradient is 0.0.
- **Labels:** Each label is an `int` from 0 to $M-1$, where $M$ is the number of keys. A negative label, a label that is too large, a `bool` or a float raises `ValueError`. Two queries may share a positive.
- **Negative pool:** It must hold at least one row.
- **Bad matrices:** An empty matrix, a ragged matrix, a shape mismatch, or an entry that is not a finite int or float raises `ValueError`. A `bool` entry also raises.
- **Overflow:** If a dot product, a score, a loss or a gradient does not fit in a float, the function raises `ValueError`.
- **Inputs:** The functions do not change their arguments.
