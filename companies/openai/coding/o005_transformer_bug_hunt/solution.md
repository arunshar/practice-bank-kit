# o005: solution

This file reveals the planted bugs. Finish the drill before you read it.

**Clarifying questions:**

- Are the tests complete, or can a bug hide behind passing tests?
- Is the model a causal language model with learned positions and pre-norm blocks?
- About how many bugs are there, and are the sections marked?
- May I add prints, asserts and small tests of my own?
- For the cache: is a skeleton class supplied, and can one call carry several new tokens?
- For the classifier: should I average over the positions or read the last one, and can the rows contain padding?

**Brute force:** One slow way is to change a line, train again, and watch the loss. With $m$ suspicious lines and $c$ candidate edits per line, trying every combination of edits costs up to $(c + 1)^m$ training runs. The loss is also a poor signal, because two of the bugs below lower it.

A reference model made of plain Python loops is a better slow tool. It costs $O(L \cdot (T^2 E + T E^2) + T E V)$ scalar steps for one sequence with $L$ layers and $V$ tokens in the vocabulary, and it shows whether the forward pass is right. The tests use one.

**Optimal approach:** Check one property at a time, in the order in which the data flows. Each check separates one family of bugs from the rest.

| Step | Check | What a failure means |
|---|---|---|
| 1 | Run one forward pass and write down every shape | a wrong `Linear` size or a wrong reshape |
| 2 | Compare the first loss with $\ln V$ | bad initialization or a wrong loss |
| 3 | Check that every table and layer is in the list of parameters, run one step, and require that every parameter has a gradient and moves | a missing backward pass, a tensor that is not a parameter, or a result that is computed and not used |
| 4 | Change a later token, and require that earlier scores stay the same | a mask or softmax error |
| 5 | Overfit one tiny batch whose answer depends on position | missing positions or a broken training step |
| 6 | Read the attention code name by name, and compare it with the formula | a missing scale or a wrong variable |

The key insight is that a falling loss does not prove that the model is correct. A model that can see the future copies the answer, so its training loss is too good.

**The bugs in `starter_buggy.py`:** The source names these four kinds, and the exact lines are mine.

| Bug | Fix | Why it is a bug |
|---|---|---|
| The positional table is a plain array of zeros, so it is not a parameter | Create a trainable table of shape `[block_size, n_embd]` with small random values | Every position adds the same vector. Attention adds up its inputs in no particular order, so the model gets no direct signal about order. |
| Hidden scores become 0 | Fill them with $-\infty$ before the softmax | $e^0 = 1$, so a later token still gets a positive weight, and its value leaks into the output. $e^{-\infty} = 0$ removes it. |
| `loss.backward()` is missing | Call it after the loss and before `optimizer.step()` | No parameter has a gradient, so the optimizer skips all of them without an error, and the loss stays exactly constant. |
| `proj` takes `head_dim` inputs | It takes `n_embd` inputs | The heads are joined before this layer, so each token has $H \cdot D = E$ numbers. With one head the two sizes agree and the bug is hidden. |

**The bugs in `starter_buggy_2.py`:** The source mentions the first three kinds, and the fourth is mine.

| Bug | Fix | Why it is a bug |
|---|---|---|
| The scores are not divided by $\sqrt{D}$ | Restore the scale | For independent entries with mean 0 and variance 1, a dot product has variance $D$. Large scores push the softmax toward one key, and its gradient gets small. |
| The softmax runs over the queries (`axis=-2`) | Use `axis=-1`, the keys | The weights of one query must sum to 1. On the wrong axis, a later query also enters the sum of an earlier one, so the future leaks even with a correct mask. |
| The output is built from `v`, and `y` is never used | Reshape `y` | Attention is computed and thrown away. Both arrays have the same shape, so nothing fails, and `query` and `key` get no gradient. |
| `optimizer.zero_grad()` is missing | Call it before the backward pass | Gradients add up over the steps, so each update follows a sum of old gradients. |

**What I measured:** I planted each bug alone in the correct code. The first task is example 3. The second task is a random batch of 8 sequences, trained for 301 steps. The batch is `np.random.default_rng(0).integers(0, 8, (8, 9))`, and the model is `Config(vocab_size=8, block_size=8)`. Some of its sequences share a first token, so a causal model cannot predict them perfectly. The lowest possible causal loss on that batch is `0.0732`, and one test checks that the trained loss lands just above it.

| Bug alone | Stairs, last loss | Random batch, last loss | Tests that catch it |
|---|---|---|---|
| none | 0.0011 | 0.0739 | none |
| frozen zero positions | 0.2402 | 0.0737 | example 3, position table, plain loops |
| mask filled with 0 | 0.0011 | **0.0005** | later tokens, plain loops, causal limit |
| no backward pass | 1.3909, unchanged | 2.0675, unchanged | example 3, every parameter moves, gradients do not pile up, causal limit |
| wrong `proj` size | shape error | shape error | most base tests |
| no scale | 0.0011 | 0.0738 | plain loops only |
| softmax over queries | 0.0012 | **0.0006** | later tokens, plain loops, causal limit |
| `v` in place of `y` | 0.0011 | 0.5029 | plain loops, every parameter moves, gradient check, causal limit |
| no `zero_grad` | 2.8804 | 15.5415 | example 3, gradients do not pile up, causal limit |

The two bold losses are below the causal limit, so those models must see the future. The missing scale does not hurt this small model at all, and only a comparison with a reference finds it.

The value 0.2402 also has a reason. Without positions, the first three inputs of the stairs are the same token, and their pasts hold only copies of that token. Attention takes a weighted average, and an average of equal vectors does not depend on how many there are. The model therefore gives the same answer for all three. The targets are 1, 1 and 2. The best answer is then the split $2/3$ and $1/3$, which costs $0.6365$ on average. Three of the eight positions pay it, so the mean loss is at least $3 \cdot 0.6365 / 8 = 0.2387$.

**Why it is optimal:** A hunt for bugs has no useful complexity bound, so this argument covers coverage. The plain-loop comparison pins the forward pass on random inputs. The finite-difference check pins the gradients. The training-step tests pin the order of the four calls. A bug in the base code has to change the forward pass, the gradients or the update, so it has a test that looks at the right part. This is not a proof, because the tests sample inputs.

For the cache, take one new token in one layer. Its softmax weights are positive on all visible keys, so its attention output depends on every cached value. Any exact method must read all $P \cdot E$ of them. The cached step does $O(S E + E^2)$ work per layer with $S = P + 1$, and the $E^2$ part is the cost of the linear layers.

**Complexity:** $L$ layers, batch $B$, $T$ new tokens, $S = P + T$.

| Quantity | Cost |
|---|---|
| One forward pass | $O(L \cdot B \cdot (T S E + T E^2) + B T E V)$ |
| Training step | a constant factor more than the forward pass |
| Cache size | $2 \cdot L \cdot B \cdot S \cdot E$ numbers |
| Writing $N$ tokens with the cache, without the head | $O(L \cdot B \cdot (N^2 E + N E^2))$ |
| Writing $N$ tokens without it, without the head | $O(L \cdot B \cdot (N^3 E + N^2 E^2))$ |

**Variants:**

1. **The marked version:** The comments save search time, so the interviewer grades the explanation. For each bug, say what the line does now, what it should do, and which symptom the bug causes. In one account a bug sits in the loss function. I read that as the missing backward call, and I still check the shift of the targets, the axis and the reduction there.
2. **Quieter bugs:** Run the checks for steps 3 and 4 first, because the shapes are all correct. Then read each name literally, and ask of every variable where it was last assigned.
3. **KV cache from scratch:** See follow-up 2.

**The same fixes in PyTorch:** I did not run this listing, because PyTorch is not installed here. The NumPy code is tested.

```python
# not run
self.pos_emb = nn.Embedding(block_size, n_embd)           # not zeros in a buffer
nn.init.normal_(self.pos_emb.weight, std=0.02)
self.proj = nn.Linear(n_embd, n_embd)                      # not head_dim inputs

scores = q @ k.transpose(-2, -1) / math.sqrt(head_dim)
scores = scores.masked_fill(~allowed, float("-inf"))       # not 0
weights = scores.softmax(dim=-1)
y = (weights @ v).transpose(1, 2).contiguous().view(B, T, n_embd)

optimizer.zero_grad()
loss = F.cross_entropy(logits.view(-1, V), targets.view(-1))
loss.backward()                                            # was missing
optimizer.step()

# KV cache, inside attention, for T new tokens
P = 0 if past is None else past[0].size(2)
if past is not None:
    k = torch.cat([past[0], k], dim=2)
    v = torch.cat([past[1], v], dim=2)
allowed = torch.arange(P + T)[None, :] <= P + torch.arange(T)[:, None]
```

**Follow-ups:**

1. **Follow-up A, a classifier:**
   - The body stays, and `_hidden` returns one vector per token. I pool these into one vector per row, and a new `Linear(n_embd, n_classes)` head scores the classes. The target is now one label per row, and the prediction is the argmax over classes.
   - `cross_entropy` accepts any leading shape, so `train_step` does not change. For two classes, one score with a binary cross-entropy loss is equivalent. Two scores keep the code the same for more classes.
   - The mean must divide by the number of real tokens. Padding after the text cannot change the hidden vectors of the real tokens, because the causal mask hides it. The pooling step is therefore the only place that needs the lengths.
   - For odd and even, I write numbers with a fixed width, so the last digit always has the same position. In the tests, a one-layer model trains on 512 of the numbers from 0 to 999, and it labels the other 488 correctly with either pooling. I would also say aloud that `n % 2` solves the real task.
2. **Follow-up B, a KV cache:** Four places change.
   - **Attention:** Project only the new tokens. Append their keys and values to this layer's arrays on the token axis, and let the new queries look at everything stored.
   - **Mask:** Row $i$ may see column $j$ when $j \le P + i$. A triangle that starts in the upper left corner of the $T \times S$ matrix uses $j \le i$, and it hides cached tokens. For one new token without padding, the correct row is all True.
   - **Positions:** The new tokens use positions $P, P + 1, \dots$ and not $0, 1, \dots$
   - **Plumbing:** The model passes the cache and the layer number to each block. `P` is read before the first layer appends, because the length changes during the pass.
3. **Proof that it is correct:** I compare one full pass with the same tokens in chunks, for many random splits, within `1e-9`. Single tokens alone are not enough, because a mask that is skipped only in cached calls passes that test. Chunks after a nonempty cache test the offset of the mask and of the positions. In float32 I would use a looser tolerance, such as `1e-5`.
4. **Reset and dropout:** Every layer must be emptied before an unrelated sequence. Otherwise the new text attends to the old one, and its positions start too late. Dropout must be off, because it draws random numbers, and the two modes would then differ even when the code is right. The code refuses a cached call while dropout is active.
5. **Memory and time:** The cache holds $2 L B S E$ numbers. With $L = 32$, $B = 1$, $S = 8192$ and $E = 4096$, that is $2{,}147{,}483{,}648$ numbers, or 4 GiB in float16. Fewer KV heads reduce it, and grouped-query attention does this. My `append` joins arrays, so it copies the old tokens at every step. A buffer with a fixed capacity avoids the copy. The time per new token falls from a full pass over $S$ tokens to a pass over one token.
6. **Mask in a classifier:** The task allows every token to see the whole input, so the causal mask can go. Without it, attention needs a padding mask. Keeping it is reasonable when the body was pretrained as a causal model. In that case the last real token has seen everything, and pooling on it is natural.
7. **A flat loss on real data:** First, I check that a batch is what I think it is: decode some tokens, and check the shift of the targets by one. Then I compare the first loss with $\ln V$ and overfit one batch. If that works, the model code is probably fine, and I look at the learning rate, the gradient norms, the data order and the padding in the loss.

**Pitfalls:**

- **Zeros are not the whole story for positions:** A trainable table that starts at zero also learns the stairs here, with a last loss of 0.0011. The frozen table is the defect. Say this precisely, and do not claim that zero initialization can never work.
- **A table with the wrong number of rows:** `nn.Embedding(vocab_size, n_embd)` for positions works until a position reaches the vocabulary size. Test with more positions than tokens.
- **Mask polarity:** Decide whether True means "may look" or "hide". One stray `~` inverts the model.
- **A large finite fill:** A value such as $-10^9$ is usually fine in float32, but it does not fit in float16.
- **A row with every key hidden:** The softmax of a row of $-\infty$ is NaN. This cannot happen with a causal mask alone, because a token sees itself. It can happen with left padding.
- **Mask after the softmax:** Setting weights to 0 afterwards leaves rows that do not sum to 1.
- **`view` without `transpose`:** Joining the heads needs the transpose first. Without it, the shapes fit and the numbers are mixed.
- **Negative ids:** In NumPy, id $-1$ reads the last row of a table without an error. The code checks the range.
- **A crash hides the rest:** In the first drill file, only the wrong size raises an error. Do not stop when the crash is gone.

**How to say it in the interview:**

1. "I will read the model once from top to bottom and write the shapes next to each line. Then I will run the tests."
2. "This crash comes from the projection. The heads are already joined, so it needs `n_embd` inputs."
3. "The loss is exactly constant, so nothing updates. The backward call is missing. I will also print the parameter names. The position table is not in that list, so it is not trained."
4. "Now the loss falls, but I do not trust it yet. I change the last token, and the earlier scores move, so the mask leaks. Zero is a normal score, and only minus infinity gives a weight of zero."
5. "I will overfit one sequence whose answer depends on position, and compare the model with a slow loop."
6. "For the cache, three things depend on the past length P: the positions, the mask and the append. I will check random chunks against the full pass."
