# o007 solution: 1-nearest-neighbour in NumPy, then as a Wx+b network

**Clarifying questions:**

1. Is each point a row, so that `X_train` is `(n, d)`? I assume yes.
2. How are ties broken? The smallest training index wins, and `np.argmin` returns the first minimum.
3. Must Part 2 return a hard index, probabilities, or class scores? I return the probabilities and the index.
4. Does the no-loop rule also ban a loop over blocks of queries when memory is short? I assume that it bans loops over points only.
5. Can the inputs be integer images? If so, I convert to float64 before I square anything.

**Brute force:** Loop over every query and every training point, add up the squared differences, and keep the smallest. This takes $O(mnd)$ time and $O(1)$ extra memory per query. The Python loops make it slow. A direct NumPy version, `((X_query[:, None, :] - X_train[None, :, :]) ** 2).sum(axis=2)`, has no loop. It builds an $(m, n, d)$ array, so it needs $O(mnd)$ memory.

**Optimal approach:** Expand the square.

$$\|q - x_i\|^2 = \|q\|^2 - 2\, q \cdot x_i + \|x_i\|^2$$

The cross term for all pairs is one matrix product, so the $(m, n, d)$ array is never built. The shapes in Part 1 are:

| Array | Expression | Shape |
|---|---|---|
| `train_sq` | `np.sum(train * train, axis=1)` | `(n,)` |
| `query_sq` | `np.sum(query * query, axis=1, keepdims=True)` | `(m, 1)` |
| `cross` | `query @ train.T` | `(m, n)` |
| `dist2` | `query_sq + train_sq - 2 * cross` | `(m, n)` |
| `nn_idx` | `np.argmin(dist2, axis=1)` | `(m,)` |

Part 2 uses the same identity. For a fixed query, $\|q\|^2$ is the same number for every $i$, so it cannot change which $i$ wins. Define

$$z_i = 2\, x_i \cdot q - \|x_i\|^2, \qquad \|q - x_i\|^2 = \|q\|^2 - z_i.$$

The smallest distance is therefore the largest $z_i$, and $z$ is affine in $q$. In batch form the layer is `logits = X_query @ W + b`, with `W = 2 * X_train.T` of shape `(d, n)` and `b = -||x_i||^2` of shape `(n,)`. Each training point is one output unit. The training step only copies the data into the weights.

In the worked example, the query $(1, 0)$ has logits $(0, -8, -9)$ and squared distances $(1, 9, 10)$. Each pair adds up to $\|q\|^2 = 1$.

**Why it is optimal:** Any exact method must read all $nd$ training values for a single query when $n \ge 2$. Take $q = 0$ and set every training value to 1, with a different label on every point. All points tie, so the answer is point 0. Suppose that a method skips one value of point $i$. If $i \ne 0$, change that value to 0, and point $i$ becomes strictly closest. If $i = 0$, change it to 2, and point 0 is no longer closest. The method sees the same input and gives the same answer, so it is wrong in one of the two cases. One query costs $O(nd)$ here, which matches this bound.

I do not claim that $O(mnd)$ is a lower bound for a batch. Fast matrix multiplication has a smaller exponent in theory, and an index built in advance can skip points when $d$ is small.

**Complexity:** Both parts take $O(mnd)$ time, and the matrix product dominates. They use $O(mn)$ memory for the distance or logit matrix. They also use $O((m + n)d)$ memory for the squared entries, the weights and any float64 copies of the inputs. This part is the larger one when there are few queries and many features. The block version uses $O(\text{block} \cdot n)$ memory for its matrix, plus at most $O((m + n)d)$ for the squared entries and the copies of the inputs.

**Variants:**

1. **Single query:** `W1 = 2 * X_train` has shape `(n, d)`, and `z = W1 @ q + b1` has shape `(n,)`. Row $i$ of `W1` is $2x_i^T$. The batched form stacks queries as rows, so it is the transpose of the column form: $(W_1 q)^T = q^T W_1^T$ and $W = W_1^T$. That explains `(n, d)` against `(d, n)`. The bias has shape `(n,)` in both forms, and it broadcasts over the batch.
2. **Class scores:** Build one-hot labels of shape `(n, c)` and return `softmax(logits, axis=1) @ Y_onehot`, which has shape `(m, c)`. This is a second linear layer without a bias. If the first activation is a one-hot argmax instead of softmax, the same two layers give the hard 1-NN class exactly.
3. **L1 distance:** The network needs a hidden layer. The direct construction uses $|u| = \mathrm{relu}(u) + \mathrm{relu}(-u)$, so it has $2 \cdot n \cdot d$ hidden units. Half of them are enough, because $|u| = 2\,\mathrm{relu}(u) - u$ gives

   $$-\sum_j |q_j - x_{ij}| = -2\sum_j \mathrm{relu}(q_j - x_{ij}) + \sum_j q_j - \sum_j x_{ij}.$$

   The term $\sum_j q_j$ is the same for every $i$, so it drops out just as $\|q\|^2$ did. The network is Linear, ReLU, Linear with $nd$ hidden units. The first weight matrix is $(d, nd)$ and the second is $(nd, n)$. Both are mostly zeros, so real code would compute the differences by broadcasting. The dense form only shows that a network can do it. The code builds the dense form, so it stores $O(nd^2 + n^2 d + mnd)$ numbers. With at least one query, it takes $O(mnd(n + d))$ time. Broadcasting takes $O(mnd)$ time.
4. **Cosine similarity:** Divide every vector by its length. Then `W` is the transposed matrix of unit training vectors and `b` is 0, because all the lengths are equal. Dividing the query by its length does not change the winner, but it turns the scores into true cosines. The code divides each row by its largest absolute entry first. This avoids overflow and underflow, and rows that are exact positive multiples of one another get the same unit vector. The matrix product can still round two equal columns differently, so the smallest index is not guaranteed when there are several rows and queries. When this tie matters, keep only the first copy of each unit row, in the original order, before the product. `np.unique` with `axis=0` and `return_index=True` finds these first copies.
5. **Large batches:** Process the queries in blocks, and keep only the winning index of each query.

**Follow-ups:**

1. **Why squared distance?** The square root is strictly increasing on non-negative numbers, so it does not change the argmin. The squared form also turns into an affine score.
2. **Which part is missing?** The network leaves out $\|q\|^2$. It is one constant per query, so it shifts all scores in a row equally. It also cancels inside softmax, so the probabilities are unchanged.
3. **Why does softmax keep the answer?** All entries of a row are divided by the same positive sum, and $e^x$ is strictly increasing, so the order of the logits is kept. This holds for exact numbers. In float64, two different logits can round to the same probability. With training points $10^{-9}$ and $0$ and the query $0$, both probabilities round to the same value and `argmax(probs)` returns index 0. The nearest point is index 1. My code takes the argmax of the logits.
4. **Are class scores the same as 1-NN?** They are not the same. The score of a class is a sum of $e^{-\|q - x_i\|^2}$ over its points, divided by the total. Take the query 0, class 0 at 0.1, and class 1 at 0.2 and at $-0.2$. The nearest label is 0, but two points vote for class 1, so class 1 has the larger score. Multiplying the logits by a large constant $\beta$ moves the soft vote toward hard 1-NN when the nearest point is unique.
5. **Cost and scale:** The time is $O(mnd)$ and the memory is $O(mn + (m + n)d)$. I would use blocks first, then a GPU for the matrix product. For very large $n$ I would use approximate search, such as an inverted-file index or a graph index like HNSW. These give up some recall for speed, so I would measure recall against the exact method on a sample.
6. **Can one affine layer express L1?** It cannot do so in general. Take the training points $(0, 0)$ and $(2, 1)$. The queries $(1.5, -1)$, $(1.5, 0)$ and $(0.5, 1)$ are each equally far from both points in L1. With one affine layer, $z_0 - z_1$ is an affine function of the query. Suppose that argmax matches L1 at every query that is not a tie. Each of the three tie points has queries of both kinds arbitrarily close to it, so by continuity $z_0 - z_1$ is zero there. The three points are not on one line, so the affine function is zero everywhere. Then no query could prefer point 1 strictly, which is a contradiction. With $d = 1$, L1 and L2 choose the same point, so one layer is enough in that case.
7. **How does it relate to attention?** The class scores have the form $\mathrm{softmax}(QK^T + b)V$. The keys are the training points times 2, the values are the one-hot labels, and the bias corrects for the length of each key. Attention with one query is a soft lookup, and 1-NN is its hard limit.

**Pitfalls:**

- **Missing `keepdims`:** `query_sq` then has shape `(m,)`. NumPy raises an error for most shapes, but it silently gives wrong distances when $m = n$. Test with equal counts.
- **Wrong axis:** `argmin` and `softmax` run over the training points, which is axis 1.
- **Wrong orientation of W:** `X_query @ W` needs `(d, n)`. When $n = d$, the wrong orientation runs without an error.
- **Small integer types:** `uint8` values wrap around when squared, so convert first.
- **Softmax overflow:** Subtract the row maximum before `np.exp`.
- **Clipping distances:** Rounding can make an expanded distance slightly negative. That is harmless for argmin. Clipping at zero before the argmin can create a false tie.
- **Data far from the origin:** The expansion subtracts large numbers. I ran the training points 0, 1 and 2 with the query 1.9, all shifted by $10^9$, and both parts returned an index other than 2. Subtracting `X_train[0]` from both inputs fixed it, because distances do not change when everything shifts together.
- **Negative labels:** In `class_scores`, a label of $-1$ would silently select the last class. The code checks both ends of the range.

**Practice from the source:** Practice vectorized NumPy and `einsum` until the indices are automatic. Derive the affine form by hand several times. Then write a small Linear, Activation, Linear framework in NumPy and run 1-NN through it.

**How to say it in the interview:**

1. "I will fix the shapes first: train is n by d, queries are m by d, and the output has length m. Ties go to the smallest index."
2. "The naive broadcast builds an m by n by d array. I expand the square so that the only large step is one matrix product."
3. Write Part 1, say each shape aloud, and point out `keepdims`. Run the small example that has a tie.
4. "The squared length of the query is the same for every training point, so I drop it. The rest is affine in the query, so the weights are twice the training points and the bias is minus their squared lengths."
5. "Softmax keeps the order, so the argmax is the nearest neighbour. I take the argmax on the logits, because the exponential can round two scores to the same value."
6. Close with the cost, the block version, and the L1 case, where one affine layer is not enough and a ReLU layer is needed.
