# w035 solution: Scaled dot-product attention and a small transformer block

The source gave only a short summary, so there is no source example to check. The examples in `question.md` are mine, and the tests confirm each one.

**Clarifying questions:**

- May I use NumPy, or do you want PyTorch? I write NumPy and can show the PyTorch form after it.
- Does True in the mask mean "may attend" or "blocked"? I use "may attend". Libraries disagree, so I state it aloud.
- What should a query with no allowed key return? I return zeros, because NaN would spread through the next layers.
- Should the block normalize before or after each step? I normalize before by default and support both.
- Do you need the backward pass? I assume that the forward pass is enough.

**Brute force:** Loop over every query, every key and every feature in Python. Then loop again to average the values. For q queries, k keys, d features and v value columns, this takes $O(qk(d + v))$ interpreted steps. The test file uses this version as its reference.

**Optimal approach:** Keep the same arithmetic and let array operations run the loops.

1. **Scores:** `q @ swapaxes(k, -1, -2) / sqrt(d)` gives a (..., q, k) table. Entry (i, j) is the dot product of query i and key j.
2. **Mask:** Replace each blocked score with $-\infty$ before the softmax.
3. **Softmax:** Subtract the largest allowed score of the row, take `exp`, and divide by the row sum.
4. **Output:** `weights @ v` forms every weighted sum at once.

The key insight is that a softmax does not change when one constant is subtracted from the whole row. The factor $e^{-c}$ appears in the numerator and in the denominator, so it cancels. With $c$ equal to the row maximum, the largest exponent is 0, so `exp` cannot overflow. The row sum is then at least 1, so the division is safe.

A blocked score of $-\infty$ becomes a weight of exactly 0, and the allowed weights still sum to 1. A row with no allowed key needs its own rule, because its maximum is $-\infty$ and $-\infty - (-\infty)$ is NaN. The code subtracts 0 there and divides by 1, so the row becomes zeros.

**Why it is optimal:** The function returns q·k weights and q·v output numbers, so any method must write that many values. The softmax also needs all the scores, because in a row with two or more allowed keys, changing one allowed score changes every allowed weight. I do not claim that the factor d is a lower bound, because fast matrix multiplication can compute the score table in fewer operations. The matrix product is the practical choice because the numerical library runs it in compiled code.

**Complexity:**

- **Attention:** Time is $O(qk(d + v))$ per sequence. The scores and weights take $O(qk)$ memory, and the output takes $O(qv)$. The input checks also build temporary boolean arrays with the same shapes as `query`, `key` and `value`.
- **Several heads, self-attention:** For t tokens and h heads, the scores cost $h \cdot t^2 \cdot d/h = t^2 d$. The projections cost $O(td^2)$. Time is $O(t^2 d + td^2)$, and the weights take $O(ht^2)$ memory.
- **Block:** The feed-forward part adds $O(tdf)$ for hidden size f.

**Variants:**

1. **Transformer block:** The block has two steps, and each one adds its result to its input. Attention mixes information between tokens. The feed-forward part then works on each token alone.
   - `layer_norm` uses the features of one token only, so the batch and the sequence length do not affect it.
   - The two norms have separate parameters. Reusing the first pair is an easy mistake, and the random tests catch it.
   - The final output keeps the shape of `x`, so blocks can be stacked. A stack that normalizes first usually has one more norm after the last block.
2. **Second way:** `einsum("...qd,...kd->...qk", q, k)` gives the scores, and `einsum("...qk,...kv->...qv", w, v)` gives the output. The letters document the axes, so no transpose is needed. With an explicit head axis, `"...thd,...shd->...hts"` skips the axis swap too. The arithmetic is the same, and the speed depends on whether `einsum` passes the work to the matrix library.

**Follow-ups:**

1. **Masking:** A causal mask is a lower triangle that includes the diagonal, so each token sees itself and earlier tokens. A padding mask blocks key columns. It has shape (batch, 1, s), so the middle axis broadcasts over the queries. Combine the two with `&`. Setting weights to zero after the softmax is wrong, because the rest no longer sum to 1 and the blocked scores still affect them. Padded query rows still produce output, so the loss must skip them.
2. **Several heads:** Project first, then reshape (..., t, d) to (..., t, h, d/h) and swap to (..., h, t, d/h). Attention then treats the head axis as one more batch axis. Swap back before the final reshape, so that the features of one token stay together. The output matrix then mixes the heads. Several heads let one token use several different weightings for about the same time as one full-width head.
3. **Why divide by $\sqrt{d}$:** Suppose that the query and key entries are independent with mean 0 and variance 1. Each product then has mean 0 and variance 1, so the sum of d products has variance d. Dividing by $\sqrt{d}$ brings the variance back to 1. Without it, a large d gives widely spread scores, and the softmax puts almost all the weight on one key. The derivative of weight $p_i$ with respect to its own score is $p_i(1 - p_i)$, which is close to 0 there, so learning slows down.
4. **Long sequences:** Both time and weight memory grow with $t^2$. Memory-efficient kernels compute the result in blocks and never store the full table, so memory falls while time stays quadratic. Local windows or sparse patterns reduce the time, but they block some token pairs. For driving scenes, I would also reduce t by keeping only the agents and map elements near the vehicle.
5. **One token at a time:** Store the projected keys and values of earlier tokens. Each step projects only the new token, appends its key and value, and scores one query against the t stored keys. The attention step then costs $O(td)$, where recomputing the whole sequence costs $O(t^2 d)$. This works because a causal mask keeps earlier outputs unchanged. The cache takes $O(td)$ memory per layer.
6. **Norm placement:** Normalizing first leaves a direct additive path from input to output, so gradients reach early layers without passing through a norm. Deep stacks are usually easier to train this way. The original transformer paper normalized after each step, and that form usually needs a learning-rate warm-up.
7. **PyTorch and testing:** This sketch was not run, because PyTorch is not installed here.

   ```python
   def attention(q, k, v, mask=None):
       scores = q @ k.transpose(-2, -1) / math.sqrt(q.size(-1))
       if mask is not None:
           scores = scores.masked_fill(~mask, float("-inf"))
       weights = scores.softmax(dim=-1)  # a row with no True entry gives NaN here
       return weights @ v, weights
   ```

   `torch.nn.functional.scaled_dot_product_attention` reads a True mask entry as "may attend". The `key_padding_mask` of `nn.MultiheadAttention` reads True as "ignore", which is the opposite. I would test against a loop version, and I would compare with the library call. Three properties also make good tests:
   - The weights of each row with an allowed key sum to 1.
   - Changing a later token leaves earlier outputs unchanged under a causal mask.
   - Shuffling the tokens without a mask shuffles the outputs the same way. This also shows why the model needs position information.

**Pitfalls:**

- Dividing by the square root of the full d inside each head is wrong. Each head has d / h features.
- Reshaping the head outputs without the swap gives the right shape and wrong numbers, so shape checks do not find it.
- A (batch, t, s) mask must become (batch, 1, t, s) before it meets the head axis. If the batch size equals the number of heads, the missing axis raises no error, and the mask lands on the wrong axis.
- Taking the row maximum before applying the mask can make every allowed `exp` underflow to 0.
- `exp` of a raw score overflows in float64 a little above 709.
- Adding `eps` after the square root in `layer_norm` gives different numbers from the usual definition.
- `np.tril(..., k=-1)` blocks the diagonal and leaves the first token with nothing to attend to.

**How to say it in the interview:**

1. "I will write attention in NumPy first, with True in the mask meaning that a pair may attend. Then I will add heads and the block."
2. "The shapes are q by d, k by d and k by v. The scores are q by k, and I divide by root d to keep their variance near 1."
3. "I subtract the row maximum before the exponential, so it cannot overflow. I mask with minus infinity before the softmax, so the allowed weights still sum to 1."
4. "For several heads, I treat the head axis as another batch axis. I must swap it back before I join the heads."
5. "The block is attention and then a feed-forward layer. Each one has a norm and a residual connection, and I normalize first."
6. "I will test a small case by hand, then check that a future token cannot change an earlier output. The cost is t squared times d, plus the projections."
