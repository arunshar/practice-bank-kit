# n021: Query, key and value attention with einsum

- **Kind:** coding
- **Topic:** attention and Transformers
- **Roles:** MLE, RE, RS
- **Level:** not shown
- **Round:** research-track phone screen, 55 minutes, with about 40 minutes of programming and some short ML questions
- **Reported month:** not shown (2026)
- **Mentions:** 2 related discussions, with a low frequency label
- **Source:** a reported Anthropic interview (2026)

Only a two-sentence summary was available. It says that this is one of several research-track phone screens. The programming covers sequence models and scaled dot-product attention. The recruiter tells candidates to be comfortable with einsum and with reading equations. The tags also name transformers and NumPy. The signatures, equations, examples, variants and follow-ups below are mine, and they follow the standard form of the topic.

## Problem

You receive attention as equations, and you turn the equations into NumPy code. Write every tensor contraction as an `np.einsum` call, and state the shape of each result. Do not call a ready-made attention or softmax function.

**Part 1:** Write `attention(q, k, v, mask=None)`. For query position $i$, key position $j$ and value column $c$:

$$s_{ij} = \frac{1}{\sqrt{d}} \sum_{a} q_{ia} k_{ja}, \qquad a_{ij} = \frac{e^{s_{ij}}}{\sum_{j'} e^{s_{ij'}}}, \qquad y_{ic} = \sum_j a_{ij} v_{jc}$$

- `q` has shape `(..., Lq, d)`, `k` has shape `(..., Lk, d)` and `v` has shape `(..., Lk, e)`. The leading axes `...` are independent copies of the problem.
- `mask` is an optional boolean array that broadcasts to `(..., Lq, Lk)`. `True` means that the query may use the key. Both sums over keys then cover the allowed keys only.
- Return the pair `(y, a)` with shapes `(..., Lq, e)` and `(..., Lq, Lk)`.

**Part 2:** Write `multi_head_attention(x, w_q, w_k, w_v, w_o, mask=None, context=None)`. For batch item $b$ and head $h$:

$$Q_{bhia} = \sum_m x_{bim} W^Q_{hma}, \qquad K_{bhja} = \sum_m x_{bjm} W^K_{hma}, \qquad V_{bhjc} = \sum_m x_{bjm} W^V_{hmc}$$

$$Y_{bh} = \text{attention}(Q_{bh}, K_{bh}, V_{bh}), \qquad \text{out}_{bin} = \sum_h \sum_c Y_{bhic} W^O_{hcn}$$

- `x` has shape `(B, L, D)`, for batch, tokens and model width.
- `w_q` and `w_k` have shape `(H, D, d)`, `w_v` has shape `(H, D, e)` and `w_o` has shape `(H, e, M)`. The result has shape `(B, L, M)`.
- `mask` has shape `(L, Lk)` or `(B, L, Lk)`, and all heads share it. `context` stays `None` in the base problem, and variant 1 explains it.

## Examples

The source supplies no examples. All the data below is mine.

**Part 1:**

| `q` | `k` | `v` | `mask` | `weights` | `output` |
|---|---|---|---|---|---|
| `[[0, 0]]` | `[[1, 2], [3, 4]]` | `[[2], [6]]` | none | `[[0.5, 0.5]]` | `[[4]]` |
| `[[2, 0, 0, 0]]` | `[[0, 0, 0, 0], [ln 3, 0, 0, 0]]` | `[[0], [4]]` | none | `[[0.25, 0.75]]` | `[[3]]` |
| 3 x 2 zeros | 3 x 2 zeros | `[[3], [5], [10]]` | lower triangle | `[[1, 0, 0], [1/2, 1/2, 0], [1/3, 1/3, 1/3]]` | `[[3], [4], [6]]` |

**Part 2:** Here `x = [[[1, 0], [0, 1]]]`. The output is rounded to 4 places.

| `w_q`, `w_k` and `w_v` | `w_o` | Output |
|---|---|---|
| `[[[1, 0], [0, 1]]]` (one head) | `[[[1, 0], [0, 1]]]` | `[[[0.6698, 0.3302], [0.3302, 0.6698]]]` |
| `[[[1], [0]], [[0], [1]]]` (two heads) | `[[[1, 0]], [[0, 1]]]` | `[[[0.7311, 0.5], [0.5, 0.7311]]]` |

## Constraints

- The source gives no sizes, no signature and no mask rule. The rules here are bank rules.
- Every axis has size at least 1.
- Inputs are finite real numbers. Scores near 1000 or -1000 must work.
- Aim to finish both parts and your own checks in about 40 minutes.

## Variants

All five variants are mine. They cover the areas that the summary names: sequence models, einsum and reading equations.

1. **Cross-attention:** Keys and values come from `context` with shape `(B, Lk, Dc)`. Queries still come from `x`. The weights `w_k` and `w_v` then have `Dc` as their middle axis.
2. **One token at a time:** Write `attention_step(token, w_q, w_k, w_v, w_o, cache=None)`. `token` has shape `(B, D)`. Return the output of shape `(B, M)` and a new cache `(keys, values)` with shapes `(B, H, t, d)` and `(B, H, t, e)`, where `t` counts the tokens seen so far. The outputs must equal those of `multi_head_attention` with a lower-triangular mask. With the two-head weights above, the tokens `[1, 0]` and `[0, 1]` give `[1, 0]` and `[0.5, 0.7311]`.
3. **Gradients:** Write `attention_backward(q, k, v, grad_output, mask=None)`. `grad_output` is the gradient of a scalar loss with respect to the output of `attention`. Return the gradients for `q`, `k` and `v`. For `q = [[0]]`, `k = [[1], [-1]]`, `v = [[0], [4]]` and `grad_output = [[1]]`, the answer is `[[-2]]`, `[[0], [0]]` and `[[0.5], [0.5]]`.
4. **Without softmax:** Write `softmax_free_attention(q, k, v, causal=False)`. Let $\phi(t) = t + 1$ for $t > 0$ and $\phi(t) = e^t$ for $t \le 0$, applied to each entry. The output is

   $$y_{ic} = \frac{\sum_j \sum_f \phi(q_{if}) \phi(k_{jf}) v_{jc}}{\sum_j \sum_f \phi(q_{if}) \phi(k_{jf})}$$

   With `causal=True`, both sums over $j$ stop at $j = i$. The code may not create any array of size `Lq` by `Lk`.

   | `q` | `k` | `v` | `causal` | Output |
   |---|---|---|---|---|
   | `[[0], [5]]` | `[[0], [2]]` | `[[4], [8]]` | false | `[[7], [7]]` |
   | `[[0], [5]]` | `[[0], [2]]` | `[[4], [8]]` | true | `[[4], [7]]` |

5. **Write einsum yourself:** Write `small_einsum(equation, *arrays)` without calling `np.einsum`. It supports explicit equations with an arrow, any number of operands, and repeated labels inside one operand.

   | Equation | Arrays | Result |
   |---|---|---|
   | `ij,jk->ik` | `[[1, 2], [3, 4]]` and `[[5], [6]]` | `[[17], [39]]` |
   | `ij->ji` | `[[1, 2], [3, 4]]` | `[[1, 3], [2, 4]]` |
   | `ii->i` | `[[1, 2], [3, 4]]` | `[1, 4]` |
   | `ij->` | `[[1, 2], [3, 4]]` | `10` |
   | `i,j->ij` | `[1, 2]` and `[3, 4]` | `[[3, 4], [6, 8]]` |

## Follow-ups

The source says that the round also has short ML questions, but it does not list them. These are mine:

1. How do you read an einsum equation, and what does each kind of letter mean?
2. Why are the scores divided by the square root of the key width?
3. Why does the mask go on the scores and not on the weights?
4. What are the time and memory costs, and what do more heads change?
5. An einsum call has three operands. Why does the order of contraction matter?
6. What does a key and value cache save during generation, and what does it cost?
7. What happens to the output when the tokens are reordered, and how does a Transformer learn about order?
8. How does attention compare with a recurrent network as a sequence model?
9. Derive the gradient with respect to the scores.
10. How would you reduce the memory of the score matrix for long inputs?

## Assumptions

- **Library:** I use NumPy with 64-bit floats, because the tags name NumPy and the question is about einsum.
- **Mask meaning:** The mask is boolean, and `True` means allowed. A mask of another type raises `ValueError`, because a 0/1 mask and an additive mask are easy to confuse.
- **Default mask:** Without a mask, each query uses every key. The code does not add a causal mask by itself.
- **Row with no allowed key:** The weights are all zero, the output row is zero, and the row adds nothing to any gradient.
- **Blocked key:** A blocked key gets weight exactly 0.
- **Ties:** Equal scores get equal weights.
- **Zero-length input:** An empty axis raises `ValueError` in every function.
- **Bad numbers:** NaN, infinity and complex inputs raise `ValueError`. A score, a projection or a result that overflows a 64-bit float raises it too. A score that overflows at a blocked pair also raises it.
- **Shape errors:** A mismatch raises `ValueError`. An axis of size 1 does not stretch to fit another size, except in `mask`.
- **Weights:** There are no bias terms. All four weights have the same head count `H`. The widths `d`, `e` and `M` are free, so `H * d` need not equal `D`.
- **Cache:** The first call passes `None`. The function does not change the cache that it receives. An empty cache raises `ValueError`.
- **Softmax-free underflow:** When all the raw weights of a query round to 0, the function raises `ValueError`. A causal call needs `Lq = Lk`.
- **Labels in `small_einsum`:** A label is one ASCII letter, and capitals differ from small letters. Spaces are ignored. An ellipsis, a missing arrow, an unknown output label or a repeated output label raises `ValueError`. The result is a float64 array, and it has zero axes when the output has no labels.
- **Left out:** There is no dropout, no positional encoding and no layer norm.
