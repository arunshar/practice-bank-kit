# o013: Prefix matrix products with a hand-written backward pass

**Kind:** coding. **Topic:** ML coding from scratch. **Roles:** RS, RE, MLE. **Level:** untagged. **Round:** tech screen or onsite coding, 75 minutes. **Reported month:** Aug 2026. **Mentions:** 8 (the listing counts eight related discussions). **Difficulty:** hard. **Frequency label:** high.

**Source:** a reported OpenAI interview (Aug 2026). A full question page was available. A second report from the same month gives only the name of the task, the 75 minutes and a passed ML phone screen.

## Problem

You get a stack `W` of `N` square matrices. Its shape is `(N, D, D)` and its entries are floating point numbers in row-major order. Compute every inclusive prefix product

`P[i] = W[0] @ W[1] @ ... @ W[i]` for `i` from `0` to `N - 1`.

All `N` products are outputs, so the last one alone is not enough. Treat the task as a small custom autograd operator. A scalar loss `L` depends on `P`, and `dP[i]` is the gradient of `L` with respect to `P[i]`. The arrays `P[i]`, `dP[i]` and `dW[i]` all have shape `(D, D)`.

The task has four parts.

- **Part 1:** Write `prefix_products_out(W, P)`. It fills an array `P` that the caller provides, and it returns `P`. Then explain why a naive in-place matrix product breaks automatic differentiation in PyTorch.
- **Part 2:** Write `prefix_products(W)`. It allocates `P` and returns it, and it leaves `W` alone.
- **Part 3:** Write `prefix_products_backward(W, dP)` by hand, without PyTorch autograd. It returns `dW`, the gradient of `L` with respect to every `W[i]`.
- **Part 4:** Write the forward and the backward again with a Hillis-Steele inclusive parallel prefix scan, whose number of parallel rounds grows like $\log N$. `hillis_steele_scan_forward(W)` returns `(P, levels)`. `levels` holds one `(step, old)` pair per round, where `old` is the array before that round. `hillis_steele_scan_backward(levels, dP)` returns `dW`.

The matrix product is associative, but it is not commutative.

## Examples

**Example 1 (input from the source):**

```
W = [[[1, 2], [0, 1]],
     [[2, 0], [1, 3]],
     [[1, 1], [0, 1]]]
```

The source asks for `P[1] == W[0] @ W[1]` and `P[2] == W[0] @ W[1] @ W[2]`. I worked out the numbers:

```
P = [[[1, 2], [0, 1]],
     [[4, 6], [1, 3]],
     [[4, 10], [1, 4]]]
```

**Example 2 (mine):** Use the same `W`, and let every entry of `dP` be `1`. The loss is then the sum of all entries of `P`.

```
dW = [[[7, 10], [7, 10]],
      [[3, 2], [9, 6]],
      [[5, 5], [9, 9]]]
```

**Example 3 (a check from the source):** Draw `W` and then `dP`, both of shape `(5, 3, 3)`, from `np.random.default_rng(0).normal`. The loss is `sum(P * dP)`. These facts must hold:

- The sequential forward and the scan forward agree.
- The sequential backward and the scan backward agree.
- `dW[2, 1, 0]` agrees with a central difference that uses `eps = 1e-6`, within a relative and an absolute tolerance of `1e-5`.

## Constraints

- The source gives no limits on `N` or `D`.
- `W` that does not have shape `(N, D, D)` raises `ValueError`, and so does `P` or `dP` with a different shape from `W`.
- `N = 0` is valid. `prefix_products_out` then returns `P` unchanged.
- NumPy is allowed, and the source uses it.

## Variants

- **Two meanings of "in place" (source):** It usually means that you write into a given `P`. Sometimes `P` is `W` itself, so the input buffer turns into the prefix products. Ask which one the interviewer wants. `prefix_products_out` must support both.
- **One product inside its own operand (from a remark in the source):** Write `matmul_into_right(A, B)`. It replaces `B` with `A @ B` without a second `D x D` matrix.
- **Batched backward (source):** Write `hillis_steele_scan_backward_batched(levels, dP)`. It returns the same `dW` with no Python loop over the matrices.
- **Bare title:** One report and the coding list name only "Prefix Matrix Products". They give no rules, so they may cover fewer parts.
- **Sibling round:** The source mentions a separate 60-minute NumPy puzzle. It is not part of this question.

## Follow-ups

1. (Source) The interviewer runs your own code in PyTorch, gets a strange error message and asks you to explain it on the spot. What does the message mean?
2. (Source) How would you package the operator as a PyTorch custom `Function`, and how would you check it?
3. (Mine) `W` was overwritten by the prefix products. Can you still compute `dW`?
4. (Mine) What do you pay for the scan, and when is it worth it?
5. (Mine) Can the backward be parallel without storing every round?
6. (Mine) What happens to the numbers when `N` is large?

## Assumptions

- **In place:** `P` may be a separate array or exactly the same array as `W`. Any other overlap, such as a shifted view of one buffer, raises `ValueError`. Two views that share no cell are fine.
- **Data types:** Float input keeps its type. Integer input gives `float64`. Complex input raises `ValueError`. `P` must be a floating NumPy array that can hold the values of `W` without loss.
- **Gradient type:** `dW` uses the wider type of `W` and `dP`. For `N <= 1` there are no `levels`, so the scan backward knows only `dP` and keeps its type.
- **Product inside an operand:** `matmul_into_right` rounds the result to the type of `B`. It raises `ValueError` when the shapes differ or are not square, when `B` is not a floating NumPy array, or when `A` and `B` share memory.
- **Small `N`:** For `N = 0` every function returns an empty stack. For `N = 1` the scan has no rounds, `P[0]` equals `W[0]`, and `dW[0]` equals `dP[0]`.
- **Rounds:** The scan runs exactly the smallest `k` with $2^k \ge N$ rounds for $N \ge 1$, and it runs none for `N = 0`. The steps are `1, 2, 4, ...`.
- **Side effects:** Only `prefix_products_out` and `matmul_into_right` change an argument. Later changes to `W` or `P` do not reach `levels`.
- **Kept output:** `prefix_products_backward` takes an optional third argument `P`, so a caller who kept the forward output can pass it. This argument is my addition.
- **Wrong cache:** `levels` that cannot belong to the shape of `dP` raise `ValueError`.
- **Order of the reported parts:** I assume that the parts come in the order 1 to 4.
