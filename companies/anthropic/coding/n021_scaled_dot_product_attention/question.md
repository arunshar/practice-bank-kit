# n021: Query, key and value attention with einsum

- **Kind:** coding
- **Topic:** attention and Transformers
- **Roles:** MLE, RE, RS
- **Level:** not shown
- **Round:** phone or technical screen on the research track, 55 minutes in Colab, with about 40 minutes of programming and some short ML questions. Documentation is allowed, and AI assistants are not.
- **Difficulty:** hard
- **Reported month:** Feb 2026 (last asked)
- **Mentions:** 2 related discussions, with a low frequency label
- **Source:** a reported Anthropic interview (Feb 2026)

The source lists the parts of the round and the standard formulas, and it says that the full prompt is not documented. You build one part of a Transformer layer yourself, in NumPy or PyTorch. Most reports describe the attention step for one head, with its softmax and its final projection. Others describe the version with several heads. Some rounds replace or extend this task with a bug hunt, which is variant 1 here. The recruiter's note names the round and asks for comfort with einsum and with reading equations. This round is not the standard coding and design round.

The two parts below cover the reported task. The exact signatures, the mask rules, the examples and all variants except the first are mine.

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
- `mask` has shape `(L, Lk)` or `(B, L, Lk)`, and all heads share it. `context` stays `None` in the base problem, and variant 2 explains it.

The source uses one set of reference sizes: model width 512, 8 heads, and a key width and a value width of 64. Be ready to trace every shape with these sizes and with any others.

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

- The source gives only the reference sizes above. The signatures and the mask rules here are bank rules.
- Every axis has size at least 1.
- Inputs are finite real numbers. Scores near 1000 or -1000 must work.
- Aim to finish both parts and your own checks in about 40 minutes.

## Variants

The source reports variant 1 and gives one sentence about it. The script, the function names and the other nine variants are mine. Variants 7 to 10 drill points that the source names: masks, numerical stability, half precision and writing the forward pass twice.

1. **Bug hunt (reported):** You get a small Transformer block in NumPy. It raises no error, but training makes no progress, and you must locate the faults. My version is `broken_block.py`, a one-layer block with a next-token loss and hand-written gradients. Three bugs are planted in it.
   - The block adds a token vector and a position vector, then attention with a residual connection, then a two-layer ReLU network with a residual connection, then a linear head. It has no layer norm.
   - `init_block(vocab, size, width, heads, seed)` returns a dictionary of weights. `block_logits(params, inputs)` returns scores of shape `(B, T, vocab)`. `block_loss_and_grads(params, tokens)` takes `(B, T + 1)` token ids and returns the mean next-token loss and one gradient per weight. `train_block(params, tokens, steps, learning_rate)` changes `params` in place by plain gradient descent and returns the loss before each step.
   - A token may use itself and earlier tokens, and never a later one.
   - To practice, paste everything below the imports of `broken_block.py` at the end of `exercise.py` and repair it there. The test class is `TransformerBlock`.
   - With seed 0, the script prints `1.3626` five times. A repaired script prints `1.401, 0.0616, 0.0112, 0.005, 0.0031`.
2. **Cross-attention:** Keys and values come from `context` with shape `(B, Lk, Dc)`. Queries still come from `x`. The weights `w_k` and `w_v` then have `Dc` as their middle axis.
3. **One token at a time:** Write `attention_step(token, w_q, w_k, w_v, w_o, cache=None)`. `token` has shape `(B, D)`. Return the output of shape `(B, M)` and a new cache `(keys, values)` with shapes `(B, H, t, d)` and `(B, H, t, e)`, where `t` counts the tokens seen so far. The outputs must equal those of `multi_head_attention` with a lower-triangular mask. With the two-head weights above, the tokens `[1, 0]` and `[0, 1]` give `[1, 0]` and `[0.5, 0.7311]`.
4. **Gradients:** Write `attention_backward(q, k, v, grad_output, mask=None)`. `grad_output` is the gradient of a scalar loss with respect to the output of `attention`. Return the gradients for `q`, `k` and `v`. For `q = [[0]]`, `k = [[1], [-1]]`, `v = [[0], [4]]` and `grad_output = [[1]]`, the answer is `[[-2]]`, `[[0], [0]]` and `[[0.5], [0.5]]`.
5. **Without softmax:** Write `softmax_free_attention(q, k, v, causal=False)`. Let $\phi(t) = t + 1$ for $t > 0$ and $\phi(t) = e^t$ for $t \le 0$, applied to each entry. The output is

   $$y_{ic} = \frac{\sum_j \sum_f \phi(q_{if}) \phi(k_{jf}) v_{jc}}{\sum_j \sum_f \phi(q_{if}) \phi(k_{jf})}$$

   With `causal=True`, both sums over $j$ stop at $j = i$. The code may not create any array of size `Lq` by `Lk`.

   | `q` | `k` | `v` | `causal` | Output |
   |---|---|---|---|---|
   | `[[0], [5]]` | `[[0], [2]]` | `[[4], [8]]` | false | `[[7], [7]]` |
   | `[[0], [5]]` | `[[0], [2]]` | `[[4], [8]]` | true | `[[4], [7]]` |

6. **Write einsum yourself:** Write `small_einsum(equation, *arrays)` without calling `np.einsum`. It supports explicit equations with an arrow, any number of operands, and repeated labels inside one operand.

   | Equation | Arrays | Result |
   |---|---|---|
   | `ij,jk->ik` | `[[1, 2], [3, 4]]` and `[[5], [6]]` | `[[17], [39]]` |
   | `ij->ji` | `[[1, 2], [3, 4]]` | `[[1, 3], [2, 4]]` |
   | `ii->i` | `[[1, 2], [3, 4]]` | `[1, 4]` |
   | `ij->` | `[[1, 2], [3, 4]]` | `10` |
   | `i,j->ij` | `[1, 2]` and `[3, 4]` | `[[3, 4], [6, 8]]` |

7. **Padding and causal masks:** Write `attention_mask(lengths, size, causal=False)`. A batch holds sequences of different lengths, padded at the end to `size` tokens. Return a boolean array of shape `(B, size, size)`, where entry `[b, i, j]` is true when token `j` is real, and also `j <= i` if `causal` is true. For `lengths = [2]` and `size = 3`, the rows are `[1, 1, 0]` three times. With `causal=True` they are `[1, 0, 0]`, `[1, 1, 0]` and `[1, 1, 0]`.
8. **Additive masks:** Write `attention_with_bias(q, k, v, bias)`, which adds an array of real numbers or minus infinity to the scaled scores before the softmax. Compare minus infinity with -1e9 as the value for a blocked key.

   | `q` | `k` | `v` | `bias` | `weights` | `output` |
   |---|---|---|---|---|---|
   | `[[0]]` | `[[1], [1]]` | `[[2], [6]]` | `[[-inf, -inf]]` | `[[0, 0]]` | `[[0]]` |
   | `[[0]]` | `[[1], [1]]` | `[[2], [6]]` | `[[-1e9, -1e9]]` | `[[0.5, 0.5]]` | `[[4]]` |

9. **The same pass with matmul and reshape:** Write `multi_head_attention_matmul(x, w_q, w_k, w_v, w_o, heads, mask=None)` without einsum. Each projection is now one matrix: `w_q` and `w_k` have shape `(D, H * d)`, `w_v` has shape `(D, H * e)` and `w_o` has shape `(H * e, M)`. The result must equal that of Part 2 for the same weights.
10. **Half precision:** Write `attention_half(q, k, v, mask=None)` for `float16` inputs. Return the output in `float16` and the weights in `float32`. With 70,000 equal keys and values of 3, the output must be about 3.

## Follow-ups

The source names the topics of questions 1 to 6. It calls question 1 the most reliable spoken question. The wording is mine, and questions 7 to 14 are mine too.

1. Why are the scores divided by the square root of the key width? Give the variance argument.
2. Why does the softmax run over the last axis?
3. How do a causal mask and a padding mask work, and why does a mask go on the scores and not on the weights?
4. Which steps keep the computation numerically stable, and what changes in half precision?
5. Trace every shape for model width 512, 8 heads and key width 64.
6. What does a key and value cache save during generation, and what does it cost?
7. How do you read an einsum equation, and what does each kind of letter mean?
8. What are the time and memory costs, and what do more heads change?
9. An einsum call has three operands. Why does the order of contraction matter?
10. What happens to the output when the tokens are reordered, and how does a Transformer learn about order?
11. How does attention compare with a recurrent network as a sequence model?
12. Derive the gradient with respect to the scores.
13. How would you reduce the memory of the score matrix for long inputs?
14. A block runs but its loss stays flat. What do you check, and in which order?

## Assumptions

- **Library:** The source allows NumPy or PyTorch. I use NumPy with 64-bit floats, and `solution.md` has the PyTorch form.
- **Mask meaning:** The mask is boolean, and `True` means allowed. A mask of another type raises `ValueError`, because a 0/1 mask and an additive mask are easy to confuse. Variant 8 takes the additive form.
- **Default mask:** Without a mask, each query uses every key. The code does not add a causal mask by itself.
- **Row with no allowed key:** The weights are all zero, the output row is zero, and the row adds nothing to any gradient.
- **Blocked key:** A blocked key gets weight exactly 0.
- **Ties:** Equal scores get equal weights.
- **Zero-length input:** An empty axis raises `ValueError` in every function.
- **Bad numbers:** NaN, infinity and complex inputs raise `ValueError`. A score, a projection or a result that overflows a 64-bit float raises it too. A score that overflows at a blocked pair also raises it.
- **Shape errors:** A mismatch raises `ValueError`. An axis of size 1 does not stretch to fit another size, except in `mask` and `bias`.
- **Weights:** There are no bias terms. All four weights have the same head count `H`. The widths `d`, `e` and `M` are free, so `H * d` need not equal `D`.
- **Cache:** The first call passes `None`. The function does not change the cache that it receives. An empty cache raises `ValueError`.
- **Softmax-free underflow:** When all the raw weights of a query round to 0, the function raises `ValueError`. A causal call needs `Lq = Lk`.
- **Labels in `small_einsum`:** A label is one ASCII letter, and capitals differ from small letters. Spaces are ignored. An ellipsis, a missing arrow, an unknown output label or a repeated output label raises `ValueError`. The result is a float64 array, and it has zero axes when the output has no labels.
- **Padding:** The real tokens come first. A length lies in `0 .. size`. The output rows of padded tokens have no meaning, and a loss must skip them.
- **Bias:** `bias` has a real number type and broadcasts to `(..., Lq, Lk)`. A boolean array, NaN, plus infinity or a sum that overflows raises `ValueError`.
- **Half precision:** All three inputs of `attention_half` must have type `float16`. A score outside the `float16` range raises `ValueError`.
- **Bug hunt limits:** Token ids outside the vocabulary, fewer than two tokens for the loss, and more input positions than `size` raise `ValueError`. So do sizes that are not positive integers and a width that is not a multiple of `heads`.
- **Left out:** There is no dropout and no layer norm. Only the block of variant 1 has position vectors.
