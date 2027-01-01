# o007: 1-nearest-neighbour in NumPy without loops, then as a Wx+b network

**Kind:** coding | **Topic:** ML coding from scratch | **Roles:** MLE, RE | **Level:** untagged | **Round:** tech screen and onsite coding, 60 minutes | **Last reported:** Oct 2026 | **Mentions:** 12 linked discussions, trend count 4 for Aug to Oct 2026 | **Difficulty:** medium | **Frequency:** high

**Source:** a reported OpenAI interview (Oct 2026). The source had a full question page, but it gave no numeric example.

## Problem

You have a small labelled training set and a batch of queries. Classify each query with the label of its single closest training point.

**Part 1:** Write the classifier in pure NumPy. You may not use any `for` loop.

```python
def one_nn_predict(
    X_train: np.ndarray,   # (n, d)
    y_train: np.ndarray,   # (n,)
    X_query: np.ndarray,   # (m, d)
) -> np.ndarray:           # (m,)
```

- Closeness is measured by squared Euclidean distance.
- When several training points are equally close, the one with the smallest index wins.

The bank also asks for `one_nn_indices(X_train, X_query)`, which returns the winning training indices instead of the labels.

**Part 2:** Rewrite Part 1 as the forward pass of a neural network with one or more layers. The network must compute `Y = Wx + b` and must use an activation function. Softmax or argmax may play the role of the activation.

- `network_parameters(X_train)` returns `(W, b)` with shapes `(d, n)` and `(n,)`.
- `one_nn_network_forward(X_train, X_query)` returns `(probs, nn_idx)` with shapes `(m, n)` and `(m,)`.
- `softmax(x, axis=-1)` is the helper for the activation.

Expect the interviewer to ask for the shape of every array as you write it. The source says that a round on finding bugs in a Transformer often appears in the same loop.

## Examples

The source had no numeric example. All of the examples below were made for this bank.

```text
X_train = [[0, 0], [4, 0], [0, 3]]
y_train = [10, 20, 30]
X_query = [[1, 0], [3, 1], [0, 2], [2, 0]]

squared distances, one row per query:
  [ 1,  9, 10]
  [10,  2, 13]
  [ 4, 20,  1]
  [ 4,  4, 13]      <- tie between index 0 and index 1

one_nn_predict         -> [10, 20, 30, 10]
one_nn_network_forward -> nn_idx = [0, 1, 2, 0], probs has shape (4, 3)
```

Two training points at the same place, with labels 7 and 8, give the label 7.

## Constraints

- The source gave no size limits. Assume that an `(m, n)` matrix fits in memory, except in the block variant below.
- Parts 1 and 2 use no Python loop and no comprehension.
- Use NumPy only, without SciPy or scikit-learn.

## Variants

1. **Single query first (source):** Take one query `q` as a column vector and write the layer as `W1 q + b1`, with `W1` of shape `(n, d)`. Then write the batched row-major form and explain why the two weight matrices have different shapes. The function is `single_query_network(X_train, q)`, which returns `(z, index)`. Here `q` is a one-dimensional array of shape `(d,)` that stands for the column vector, and `z` has shape `(n,)`. Any other shape of `q` raises `ValueError`.
2. **Class scores (source):** Return one score per class instead of a hard label, as an `(m, c)` matrix. The function is `class_scores(X_train, y_train, X_query, num_classes)`.
3. **Manhattan distance (source):** Express 1-NN under L1 distance as a network. The function is `l1_network_forward(X_train, X_query)`, which returns `(scores, nn_idx)`.
4. **Cosine similarity (source):** Pick the training point with the largest cosine. The function is `cosine_one_nn_indices(X_train, X_query)`.
5. **Large batches (source idea, bank signature):** The `(m, n)` matrix no longer fits in memory. The function is `one_nn_predict_chunked(X_train, y_train, X_query, block_size)`.

## Follow-ups

The first five come from the source. The last two are additions for this bank.

1. Why is squared distance used, and not the distance itself?
2. Which part of the squared distance is missing from your Part 2 network, and why is that safe?
3. Why does softmax not change the answer?
4. Are the class scores the same classifier as hard 1-NN?
5. What are the time and memory costs, and what do you do when n is very large?
6. Can one affine layer followed by argmax express L1 nearest neighbour?
7. How does this network relate to attention?

## Assumptions

- **Ties:** The smallest training index wins. The rule is exact whenever the float64 arithmetic is exact, for example with integers of moderate size. For other data, rounding can decide between points whose distances are equal or almost equal. The error grows with the squared size of the coordinates, so data far from the origin needs care.
- **Number type:** Inputs are converted to float64 first, so `uint8` images are safe. Values are small enough that their squares do not overflow float64.
- **Shape of W:** The batched form stores one point per row, so `W` is `(d, n)`. The single-query form uses `(n, d)`.
- **Scale of the scores:** The difference of two scores in a row equals the difference of the two distances with the sign reversed. This fixes the softmax probabilities, which are proportional to the exponential of minus the squared distance.
- **Index and probabilities:** `nn_idx` must be right even when rounding makes two entries of `probs` equal.
- **Invalid input:** `ValueError` is raised for an empty training set, zero features, mismatched features, a wrong number of labels, an input that is not a matrix, and NaN or infinity.
- **No queries:** `m = 0` is valid and returns an empty array.
- **Labels:** Part 1 accepts labels of any dtype. `class_scores` needs integers from 0 to `num_classes - 1`, and it raises `ValueError` for any other label.
- **Cosine:** A zero vector raises `ValueError`, because it has no direction. Training rows that are exact positive multiples of one another tie, so the smallest index wins. The tests check this rule with two or three training rows. With more rows, rounding in the scores can break such a tie. Rounding can also decide any other tie.
- **Blocks:** A loop over blocks of queries is allowed in variant 5. A `block_size` below 1 raises `ValueError`.
