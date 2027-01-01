# n021 solution: Query, key and value attention with einsum

The source gives the standard formulas and two einsum patterns, and the code here agrees with them. It gives no full prompt and no answer. The code is checked against scalar loops, finite differences and `np.einsum`.

**Clarifying questions:**

- Are Q, K and V given, or do I project them from the tokens? I write one function for each case.
- Are the head weights stored as `(H, D, d)`, or as one `(D, D)` matrix that I must split? The first form suits einsum.
- Does `True` in the mask mean "allowed" or "blocked"?
- What should a query with no allowed key return? I return zeros.
- May I use `np.einsum` for every product, and do you want me to state shapes as I go?

**Brute force:** Loop over every query, every key and every column, exactly as the equations read. For one head this takes $O(L_q L_k (d + e))$ time. It takes $O(L_q L_k)$ memory for the weights and $O(L_q e)$ memory for the output. The array version does the same arithmetic, and it runs faster because compiled code replaces the Python loops. The test file uses the loop version as its reference.

**Optimal approach:** Attention is a soft lookup. Each query is compared with every key, the scores become weights that sum to 1, and the output is the weighted average of the values.

The key insight for einsum is that the subscripts are the equation. A letter that is missing from the output is summed. A letter that stays in the output is kept. So I can copy each formula into a string, letter by letter.

| Equation part | Einsum | Result shape |
|---|---|---|
| Project queries | `bqm,hmd->bhqd` | `(B, H, Lq, d)` |
| Project keys | `bkm,hmd->bhkd` | `(B, H, Lk, d)` |
| Project values | `bkm,hme->bhke` | `(B, H, Lk, e)` |
| Scores, then divide by $\sqrt d$ | `...qd,...kd->...qk` | `(B, H, Lq, Lk)` |
| Mask, then softmax over the last axis | not a contraction | `(B, H, Lq, Lk)` |
| Weighted average of values | `...qk,...ke->...qe` | `(B, H, Lq, e)` |
| Join heads and project | `bhqe,hen->bqn` | `(B, Lq, M)` |

The source says that interviewers look at two of these patterns, the scores and the weighted average. In PyTorch they read as follows. I ran these lines with PyTorch 2.14.0 in a separate environment, and the output matched its built-in attention function with the same causal mask. The tests in this folder need only NumPy, so they do not cover the lines.

```python
# Q, K and V have shape (B, H, T, D), where D is the width of one head.
scores = torch.einsum("bhid,bhjd->bhij", Q, K) / math.sqrt(D)        # (B, H, T, T)
scores = scores.masked_fill(~allowed, float("-inf"))                 # allowed is boolean
weights = torch.softmax(scores, dim=-1)
out = torch.einsum("bhij,bhjd->bhid", weights, V)                    # (B, H, T, D)
```

The head letter `h` is only another batch letter until the last step. There it is missing from the output, so the heads are added. This equals the usual "concatenate, then multiply by one large output matrix", because the rows of that matrix are the stacked `(e, M)` blocks.

Two details keep the numbers safe. First, softmax does not change when a constant is subtracted from a row. I subtract the row maximum, so the largest exponent becomes 0. Second, the mask sets blocked scores to $-\infty$ before the softmax, so the remaining weights still sum to 1.

**Why it is optimal:** The function returns the weights, so it must write $L_q L_k$ numbers for each head. That gives a lower bound of $\Omega(BHL_qL_k)$ on the time and output memory of this exact interface. The bound does not cover the factor $d + e$ in the running time, and I do not claim that the factor is necessary. If only the output is needed, the scores can be processed in blocks, so the quadratic memory is not required.

**Complexity:** These are the costs for self-attention with $L$ tokens.

| Part | Time | Activation memory |
|---|---|---|
| Projections | $O(BHLD(d + e) + BHLeM)$ | $O(BHL(d + e) + BLM)$ |
| Scores and weighted average | $O(BHL^2(d + e))$ | $O(BHL^2)$ |

With the common choice $d = e = D/H$ and $M = D$, the total time is $O(BLD^2 + BL^2D)$. The projections dominate when $L < D$, and the attention part dominates when $L > D$.

One training step of the block in variant 1 costs $O(BLD^2 + BL^2D + BLDV)$ for $V$ token classes, plus $O((V + P)D)$ to build and apply the gradients of the token table and of the position table with $P$ rows. `attention_mask` writes $O(B \cdot \text{size}^2)$ entries.

**Variants:**

- **Bug hunt:** `broken_block.py` holds three bugs. I check known facts in this order.

  | Check | Healthy result | Broken script |
  |---|---|---|
  | Loss over 200 steps on one sequence | It falls from about 1.40 to 0.003. | It is 1.3626 at every step. |
  | Weights of the model before and after one step | They differ. | They are identical. |
  | Row sums of the attention weights | 1 for every query | They are not 1. |
  | Gradients against finite differences | They agree to about six decimals. | They differ. |
  | Scores of early tokens after a change in a later token | They stay the same. | They change. |

  **Bug 1, the update is lost:** `value = value - learning_rate * grads[name]` gives a new array to a local name. The dictionary still holds the old one. The fix is `params[name] = value - learning_rate * grads[name]`. A loss that is equal to the last digit at every step points to the update and not to the model.

  **Bug 2, the wrong axis:** The softmax uses `axis=-2`, which is the query axis. The shape is the same, because the score matrix is square. The fix is `axis=-1` in both places. The hand-written gradient assumes a softmax over keys, so the finite-difference test also fails. The causality test fails too, because a sum over queries includes later tokens.

  **Bug 3, the mask is upside down:** `np.triu` lets a token see itself and all later tokens, so the model reads the answer. The fix is `np.tril`. This bug makes the loss look good, and the gradient test passes. A causality test finds it, and so does training on data that nobody can predict.

  `measure_block.py` repairs all but one bug at a time. The last column trains on fresh random tokens, where no honest model can get below $\ln 4 \approx 1.386$ on average.

  | Bugs left in | Loss at step 0 | Loss at step 199 | Loss on fresh random tokens, three seeds |
  |---|---|---|---|
  | none | 1.4010 | 0.0031 | 1.387, 1.387, 1.387 |
  | lost update | 1.4010 | 1.4010 | not measured |
  | wrong axis | 1.3847 | 0.0038 | 1.387, 1.387, 1.387 |
  | upside-down mask | 1.3389 | 0.0034 | 0.176, 0.176, 0.176 |

  The leaking model still cannot see the target of the last of the 8 positions, so its loss stays near $\ln 4 / 8 \approx 0.173$. The wrong axis does not show in either loss, so a falling loss does not end the hunt.
- **Cross-attention:** Only the source of the keys and values changes. The letter `k` then runs over the context length.
- **One token at a time:** `attention_step` projects one token, appends its key and value rows to the cache, and lets the single query attend to all of them. No mask is needed, because future tokens are not in the cache. Step $t$ costs $O(BHt(d + e))$ plus the projections of one token. `np.concatenate` also copies the old rows. A production version writes into a buffer that was allocated at full length.
- **Gradients:** Let $G$ be the output gradient. The product rule gives three facts.

  $$\frac{\partial \ell}{\partial v_{jc}} = \sum_i a_{ij} G_{ic}, \qquad g_{ij} = \frac{\partial \ell}{\partial a_{ij}} = \sum_c G_{ic} v_{jc}, \qquad \frac{\partial \ell}{\partial s_{ij}} = a_{ij}\Big(g_{ij} - \sum_{j'} a_{ij'} g_{ij'}\Big)$$

  Then $\partial \ell / \partial q_{ia} = \frac{1}{\sqrt d} \sum_j \frac{\partial \ell}{\partial s_{ij}} k_{ja}$, and the formula for $k$ swaps the roles of $q$ and $k$. In einsum form, a backward contraction swaps the output with the operand that you differentiate. For example, `qk,ke->qe` becomes `qk,qe->ke` for the values.
- **Without softmax:** The sum over keys can move inside, because $\phi(q_{if})$ does not depend on $j$.

  $$\sum_j \sum_f \phi(q_{if}) \phi(k_{jf}) v_{jc} = \sum_f \phi(q_{if}) \Big(\sum_j \phi(k_{jf}) v_{jc}\Big)$$

  The bracket is one $d \times e$ matrix that all queries share. The time falls to $O((L_q + L_k) d e)$ per leading index, and no pairwise array appears. The causal version updates the bracket one token at a time. This rule gives different outputs from softmax attention, so a model must be trained with it.
- **Write einsum yourself:** `small_einsum` records the size of each label, visits every assignment of values to labels, and adds one product to one output cell. A repeated label in one operand reads the diagonal without special code. The checks first read every entry of every operand. The loop then costs the product of all label sizes times the sum of the number of operands and the number of labels written in the equation. A faster version takes the diagonal for each repeated label, transposes each operand to one common label order, inserts axes of size 1, multiplies with broadcasting and sums the unused axes.
- **Padding and causal masks:** `attention_mask` compares positions with the length of each sequence, and it combines both rules with a logical and. It marks keys only. The row of a padded query still holds weights, and its output is meaningless, so the loss must skip those positions. The test fills the padding with large junk and checks that the real rows equal the rows of each sequence alone.
- **Additive masks:** The bias is 0 for an allowed key and minus infinity for a blocked key. The value -1e9 gives the same result for ordinary scores, because $e^{-10^9}$ rounds to 0. The two differ when every key of a row is blocked. Minus infinity gives NaN in a plain softmax, and this code returns zeros. With -1e9 the constant cancels, and the row quietly attends to blocked keys. The additive form also carries learned or fixed position terms, which a boolean mask cannot do.
- **Matmul and reshape:** The steps are project, reshape to `(B, L, H, d)`, swap the two middle axes, multiply, swap back, reshape to `(B, L, H * e)`, and project. The common error is to reshape straight to `(B, H, L, d)`. The shape is right and the numbers are wrong, because a reshape reads the memory in order and mixes positions with heads. Both versions do the same arithmetic.
- **Half precision:** `attention_half` computes the scores in `float16`, moves them to `float32` for the softmax and the average, and returns `float16`. Follow-up 4 explains why.

**Follow-ups:**

1. **The square root:** Assume that the $d$ entries of $q$ and $k$ are independent with mean 0 and variance 1. Each product $q_a k_a$ has mean 0 and variance $\mathbb{E}[q_a^2]\,\mathbb{E}[k_a^2] = 1$. The products are independent, so their variances add up, and $q \cdot k$ has variance $d$. Its typical size is $\sqrt d$, which is 8 for $d = 64$. Large scores push the softmax toward a single 1, and its gradient terms $a_j(1 - a_j)$ then go to 0. Dividing by $\sqrt d$ divides the variance by $d$ and brings it back to 1. The width to use is the key width of one head, and not the model width.
2. **The last axis:** The scores have shape `(..., queries, keys)`, and each query needs its own weights over the keys. So the sum must run over the key axis, which comes last because I wrote `qk` in the output. A softmax over the query axis would make the queries compete for a key, and the weights of one query would no longer sum to 1. In self-attention both axes have the same length, so the wrong axis raises no error.
3. **The masks:** A causal mask allows key $j$ for query $i$ when $j \le i$, so a token cannot see the future. A padding mask blocks keys that are not real tokens, and it differs for each sequence in the batch. Both are combined with a logical and. The mask goes on the scores, because the softmax must normalize over the allowed keys only. If I set weights to zero after the softmax, the row no longer sums to 1. The remaining weights would also still depend on the blocked keys through the denominator, so future tokens would leak into the result.
4. **Stability and half precision:** I subtract the row maximum before `exp`, so the largest exponent is 0 and nothing overflows. For a loss I compute log probabilities as $x - \max x - \log\sum e^{x - \max x}$, and I never take the log of a softmax output that may be 0. I mask with minus infinity before the softmax.
   **float16:** Its largest value is 65,504, and `exp` overflows above about 11.09. A hand-written softmax that stays in `float16` therefore fails on long rows, even after the shift. With 65,520 or more equal scores the rounded sum is infinite. A sum that adds one term at a time stops at 2048, because 2048 + 1 rounds back to 2048. So I cast the scores to `float32` for the softmax and cast the result back. In PyTorch that is `torch.softmax(scores, dim=-1, dtype=torch.float32).to(scores.dtype)`. The value -1e9 does not fit in `float16`. NumPy turns it into minus infinity, and `masked_fill` in PyTorch 2.14.0 raised an error for it in my check.
   **bfloat16:** It has about the same range as `float32`, so overflow is not the main problem. It keeps only 8 significant bits, so the sum over a long row loses accuracy. The same cast fixes that.
5. **The shapes for 512, 8 and 64:** Take `B` sequences of `T` tokens.

   | Array | Shape |
   |---|---|
   | `x` | `(B, T, 512)` |
   | `w_q`, `w_k` and `w_v` | `(8, 512, 64)` each, or one `(512, 512)` matrix each |
   | `Q`, `K` and `V` | `(B, 8, T, 64)` |
   | Scores and weights | `(B, 8, T, T)` |
   | Output of the heads | `(B, 8, T, 64)` |
   | Joined heads | `(B, T, 512)` |
   | `w_o` | `(8, 64, 512)`, or one `(512, 512)` matrix |
   | Result | `(B, T, 512)` |

   The four projections hold $4 \cdot 512 \cdot 512 = 1{,}048{,}576$ weights without bias terms.
6. **Cache:** Without a cache, each new token recomputes the keys and values of all earlier tokens. With it, step $t$ computes one new row and one row of scores. The cost is memory of $BHt(d + e)$ numbers per layer, and it grows with every token. Sharing keys and values among groups of query heads makes the cache smaller.
7. **Reading an equation:** Each comma-separated term labels the axes of one operand. A label in the output is a free index. A label that is missing from the output is summed. A label in two inputs matches their positions, so `ij,jk->ik` is a matrix product and `ij,ij->ij` is an elementwise product. A label twice in one operand takes the diagonal.
8. **Costs:** Time is $O(BLD^2 + BL^2D)$ for the common widths. More heads do not change this, because $Hd = D$. More heads do multiply the score memory, which is $BHL^2$. For $B = 1$, $H = 32$, $L = 8192$ and 2-byte scores, that is $32 \cdot 8192^2 \cdot 2$ bytes, or 4 GiB for one layer.
9. **Order of contraction:** One call such as `qf,kf,ke->qe`, evaluated in a single pass, visits every combination of the four labels. That costs $L_q L_k d e$ steps. Contracting `kf,ke->fe` first and `qf,fe->qe` second costs $(L_k + L_q) d e$ steps. `np.einsum_path` returns the order that NumPy would choose. The softmax blocks this regrouping in standard attention, because it is applied to the scores between the two products.
10. **Order of tokens:** If I reorder the keys and values together, the output does not change. If I reorder all tokens in self-attention without a mask, the output rows are reordered in the same way. So the layer cannot see positions. Transformers add position information, for example with position vectors added to the inputs or with rotations of the queries and keys. A causal mask also breaks the symmetry.
11. **Attention and recurrent networks:** A recurrent network passes a fixed-size state from step to step. Its memory does not grow with length, but training must process the tokens in order, and distant information passes through many updates. Attention connects any two positions in one layer and trains in parallel over positions. It pays with quadratic work and a cache that grows. The softmax-free variant sits between them, because its causal form is a recurrent update with a fixed-size state.
12. **Gradient for the scores:** For one row, $\partial a_j / \partial s_{j'} = a_j(\mathbb{1}[j = j'] - a_{j'})$. Multiplying by $g_j$ and summing over $j$ gives $a_{j'}(g_{j'} - \sum_j a_j g_j)$. The terms of a row add up to 0, which matches the fact that shifting all scores changes nothing.
13. **Less memory:** I can process the scores in blocks and keep only a running maximum, a running sum and a partial output for each query. FlashAttention uses this idea on GPUs. It returns the exact result with the same quadratic arithmetic, and it never writes the full score matrix to the large, slow memory. Local windows and softmax-free rules cut the arithmetic too, but they change the function.
14. **A flat loss:** I look at the loss first. If it is equal to the last digit, I compare the weights before and after one step, because the update may be lost or the learning rate may be 0. If it moves a little, I compare the gradients with finite differences on a tiny model in `float64`. Then I check the softmax axis, the scale, the residual paths and the shift between inputs and targets. I overfit one short sequence, where the loss must go close to 0. At the end I test causality, because a leaking mask makes the loss look better.

**Pitfalls:**

- The same letter must not serve two axes. Self-attention scores written as `bld,bld->bll` fail, because `l` would mean both the query and the key position. The two positions need two letters.
- `np.einsum` stretches an axis of size 1 to match another size, so a wrong shape can pass silently. The code compares shapes before the call.
- Softmax must run over keys, which is the last axis. When $L_q = L_k$, the wrong axis raises no error.
- A `(B, L, Lk)` mask needs a head axis at position 1. When $B = H$, a missing axis lines up with the heads and raises no error.
- A row of only $-\infty$ gives NaN in a plain softmax. The code replaces that row maximum with 0 and divides by 1.
- Leaving out the arrow changes the rule. NumPy then sums repeated letters and sorts the rest alphabetically. I always write the arrow.
- Plain `np.einsum` can be slower than `@`. I timed the score contraction on one machine with NumPy 2.4.6 and arrays of shape `(8, 512, 64)`. The best of several runs took about 45 ms by default, about 1.6 ms with `optimize=True`, and about 1.6 ms with `@`. The exact numbers depend on the machine and the version.

**How to say it in the interview:**

1. "I will name the axes first: b for batch, h for head, q and k for positions, d for key width and e for value width. I assume a boolean mask where true means allowed."
2. "The scores are `qd,kd->qk`, because d is summed. I divide by the square root of d." I write the shape next to each line.
3. "I mask the scores, subtract the row maximum, and take the softmax over keys. The output is `qk,ke->qe`."
4. "For several heads I add b and h to the letters. The final contraction sums over h and e, which joins the heads and projects in one step."
5. "I check a few facts. Zero queries must give the mean of the values. One token must give its value projection followed by the output projection. A lower-triangular mask must hide changes in later tokens."
6. "The time is $BLD^2 + BL^2D$ and the scores need $BHL^2$ numbers. For generation I would cache keys and values. I can derive the backward pass if that is useful."

**How to practice:** Derive the shapes of multi-head attention by hand. Then write one forward pass in two ways without looking, first with matmul and reshape and then with einsum, and compare the results. Say the variance argument of follow-up 1 aloud until it takes less than a minute.
