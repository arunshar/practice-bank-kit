# n021 solution: Query, key and value attention with einsum

The source gives only a short summary, so there was no source answer to check against. The code is checked against scalar loops, finite differences and `np.einsum`.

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

The head letter `h` is only another batch letter until the last step. There it is missing from the output, so the heads are added. This equals the usual "concatenate, then multiply by one large output matrix", because the rows of that matrix are the stacked `(e, M)` blocks.

Two details keep the numbers safe. First, softmax does not change when a constant is subtracted from a row. I subtract the row maximum, so the largest exponent becomes 0. Second, the mask sets blocked scores to $-\infty$ before the softmax, so the remaining weights still sum to 1.

**Why it is optimal:** The function returns the weights, so it must write $L_q L_k$ numbers for each head. That gives a lower bound of $\Omega(BHL_qL_k)$ on the time and output memory of this exact interface. The bound does not cover the factor $d + e$ in the running time, and I do not claim that the factor is necessary. If only the output is needed, the scores can be processed in blocks, so the quadratic memory is not required.

**Complexity:** These are the costs for self-attention with $L$ tokens.

| Part | Time | Activation memory |
|---|---|---|
| Projections | $O(BHLD(d + e) + BHLeM)$ | $O(BHL(d + e) + BLM)$ |
| Scores and weighted average | $O(BHL^2(d + e))$ | $O(BHL^2)$ |

With the common choice $d = e = D/H$ and $M = D$, the total time is $O(BLD^2 + BL^2D)$. The projections dominate when $L < D$, and the attention part dominates when $L > D$.

**Variants:**

- **Cross-attention:** Only the source of the keys and values changes. The letter `k` then runs over the context length.
- **One token at a time:** `attention_step` projects one token, appends its key and value rows to the cache, and lets the single query attend to all of them. No mask is needed, because future tokens are not in the cache. Step $t$ costs $O(BHt(d + e))$ plus the projections of one token. `np.concatenate` also copies the old rows. A production version writes into a buffer that was allocated at full length.
- **Gradients:** Let $G$ be the output gradient. The product rule gives three facts.

  $$\frac{\partial \ell}{\partial v_{jc}} = \sum_i a_{ij} G_{ic}, \qquad g_{ij} = \frac{\partial \ell}{\partial a_{ij}} = \sum_c G_{ic} v_{jc}, \qquad \frac{\partial \ell}{\partial s_{ij}} = a_{ij}\Big(g_{ij} - \sum_{j'} a_{ij'} g_{ij'}\Big)$$

  Then $\partial \ell / \partial q_{ia} = \frac{1}{\sqrt d} \sum_j \frac{\partial \ell}{\partial s_{ij}} k_{ja}$, and the formula for $k$ swaps the roles of $q$ and $k$. In einsum form, a backward contraction swaps the output with the operand that you differentiate. For example, `qk,ke->qe` becomes `qk,qe->ke` for the values.
- **Without softmax:** The sum over keys can move inside, because $\phi(q_{if})$ does not depend on $j$.

  $$\sum_j \sum_f \phi(q_{if}) \phi(k_{jf}) v_{jc} = \sum_f \phi(q_{if}) \Big(\sum_j \phi(k_{jf}) v_{jc}\Big)$$

  The bracket is one $d \times e$ matrix that all queries share. The time falls to $O((L_q + L_k) d e)$ per leading index, and no pairwise array appears. The causal version updates the bracket one token at a time. This rule gives different outputs from softmax attention, so a model must be trained with it.
- **Write einsum yourself:** `small_einsum` records the size of each label, visits every assignment of values to labels, and adds one product to one output cell. A repeated label in one operand reads the diagonal without special code. The checks first read every entry of every operand. The loop then costs the product of all label sizes times the sum of the number of operands and the number of labels written in the equation. A faster version takes the diagonal for each repeated label, transposes each operand to one common label order, inserts axes of size 1, multiplies with broadcasting and sums the unused axes.

**Follow-ups:**

1. **Reading an equation:** Each comma-separated term labels the axes of one operand. A label in the output is a free index. A label that is missing from the output is summed. A label in two inputs matches their positions, so `ij,jk->ik` is a matrix product and `ij,ij->ij` is an elementwise product. A label twice in one operand takes the diagonal.
2. **The square root:** Assume that the entries of $q$ and $k$ are independent with mean 0 and variance 1. Their dot product has variance $d$, so its typical size grows like $\sqrt d$. Large scores push softmax toward a single 1, and its gradients become very small. Dividing by $\sqrt d$ brings the variance back to 1. The width to use is the key width of one head.
3. **Mask on the scores:** The softmax must normalize over the allowed keys only. If I set weights to zero after the softmax, the row no longer sums to 1. The remaining weights would also still depend on the blocked keys through the denominator, so future tokens would leak into the result.
4. **Costs:** Time is $O(BLD^2 + BL^2D)$ for the common widths. More heads do not change this, because $Hd = D$. More heads do multiply the score memory, which is $BHL^2$. For $B = 1$, $H = 32$, $L = 8192$ and 2-byte scores, that is $32 \cdot 8192^2 \cdot 2$ bytes, or 4 GiB for one layer.
5. **Order of contraction:** One call such as `qf,kf,ke->qe`, evaluated in a single pass, visits every combination of the four labels. That costs $L_q L_k d e$ steps. Contracting `kf,ke->fe` first and `qf,fe->qe` second costs $(L_k + L_q) d e$ steps. `np.einsum_path` returns the order that NumPy would choose. The softmax blocks this regrouping in standard attention, because it is applied to the scores between the two products.
6. **Cache:** Without a cache, each new token recomputes the keys and values of all earlier tokens. With it, step $t$ computes one new row and one row of scores. The cost is memory of $BHt(d + e)$ numbers per layer, and it grows with every token. Sharing keys and values among groups of query heads makes the cache smaller.
7. **Order of tokens:** If I reorder the keys and values together, the output does not change. If I reorder all tokens in self-attention without a mask, the output rows are reordered in the same way. So the layer cannot see positions. Transformers add position information, for example with position vectors added to the inputs or with rotations of the queries and keys. A causal mask also breaks the symmetry.
8. **Attention and recurrent networks:** A recurrent network passes a fixed-size state from step to step. Its memory does not grow with length, but training must process the tokens in order, and distant information passes through many updates. Attention connects any two positions in one layer and trains in parallel over positions. It pays with quadratic work and a cache that grows. The softmax-free variant sits between them, because its causal form is a recurrent update with a fixed-size state.
9. **Gradient for the scores:** For one row, $\partial a_j / \partial s_{j'} = a_j(\mathbb{1}[j = j'] - a_{j'})$. Multiplying by $g_j$ and summing over $j$ gives $a_{j'}(g_{j'} - \sum_j a_j g_j)$. The terms of a row add up to 0, which matches the fact that shifting all scores changes nothing.
10. **Less memory:** I can process the scores in blocks and keep only a running maximum, a running sum and a partial output for each query. FlashAttention uses this idea on GPUs. It returns the exact result with the same quadratic arithmetic, and it never writes the full score matrix to the large, slow memory. Local windows and softmax-free rules cut the arithmetic too, but they change the function.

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
