# s049 solution: Tiny next-token prediction model in PyTorch

The files are `tiny_lm_torch.py` (the finished PyTorch repository), `solution.py` (the same model in NumPy with a hand-written backward pass) and `check_tiny_lm_torch.py` (checks for the PyTorch file). I ran the checks with torch 2.14.0 on a CPU, and all six passed. One of them copies the same weights into both versions and confirms that the scores, the loss and every gradient agree. After that run I added an index check to `TokenDataset` in the PyTorch file, and I have not run that check with torch.

**Clarifying questions:**

- Which model does the repository expect? I default to a small Transformer decoder and ask if the file already fixes the layer names.
- Does the dataset return inputs and targets that are already shifted, or does the model shift them inside the loss? The shift must happen exactly once.
- Is the data one long stream of tokens or separate documents? Separate documents need padding and ignored targets, or packing.
- Is there padding, and which target value marks it? PyTorch ignores -100 by default.
- Are there tests or an expected loss? If not, I will write a shape check and an overfitting check myself.
- May I use `nn.TransformerEncoderLayer` or `F.scaled_dot_product_attention`, or do you want attention written by hand?

**Brute force:** Treat every position as its own example. For each $t$, run the model on the prefix of length $t$ and predict one token. A window of length $T$ then needs $T$ forward passes. Attention on a prefix of length $t$ costs $O(t^2 D)$, so one window costs $O(T^3 D)$ for attention alone. The answers are right, and the tests use this method as the reference for the fast forward pass.

**Optimal approach:** The key insight is that one forward pass can answer all $T$ questions at once if position $t$ cannot see later tokens. The mask in attention gives exactly that guarantee. Every window of $T + 1$ tokens then trains $T$ predictions.

1. **Pairs:** Cut a chunk of `block_size + 1` tokens. The inputs are `chunk[:-1]` and the targets are `chunk[1:]`. With $N$ tokens and a stride of 1, there are $N - T$ windows, because the last target must exist.
2. **DataLoader:** `Dataset` needs only `__len__` and `__getitem__`. `DataLoader` stacks the pairs into two `(B, T)` tensors of type `long`. Shuffle the training loader and leave the validation loader in order.
3. **Layers:** Use a token embedding, a position embedding, one or more blocks, a final layer norm and a linear head with $V$ outputs. Each block has masked self-attention and a two-layer network. Each part has a layer norm before it and a residual connection around it.
4. **Attention:** Compute $\text{softmax}(QK^\top/\sqrt{d_h})V$ for each head, where $d_h = D/H$. Set the scores above the diagonal to $-\infty$ before the softmax. Setting weights to 0 after the softmax is wrong, because the rows no longer sum to 1 and future scores still affect the denominator.
5. **Loss:** Flatten the scores to `(B * T, V)` and the targets to `(B * T,)`, then call `F.cross_entropy`. It takes raw scores and applies log-softmax itself.
6. **Training loop:** For each batch, run the forward pass, clear the old gradients, call `loss.backward()`, clip the gradient norm, and call `optimizer.step()`. Store `loss.item()`, since storing the tensor keeps the whole graph in memory.
7. **Evaluation:** Use `model.eval()` and `torch.no_grad()`. Weight each batch loss by its number of real targets, so a short last batch does not distort the mean.

The core of the PyTorch answer is short:

```python
if not 0 <= i < len(self):
    raise IndexError(i)
chunk = self.tokens[i : i + self.block_size + 1]
return chunk[:-1], chunk[1:]

logits = self.head(self.ln_f(x))                       # (B, T, V)
loss = F.cross_entropy(logits.reshape(B * T, -1), targets.reshape(B * T), ignore_index=-100)

optimizer.zero_grad(set_to_none=True)
loss.backward()
nn.utils.clip_grad_norm_(model.parameters(), 1.0)
optimizer.step()
```

**The backward pass in NumPy:** An interviewer may ask what `loss.backward()` does. Four rules cover this model.

- For the scores, the gradient is $(\text{softmax}(z) - \text{one-hot}(y))/n$, where $n$ is the number of real targets. It is 0 where the target is ignored.
- For $Y = XW$, the gradients are $dW = X^\top dY$ and $dX = dY\,W^\top$.
- For a softmax row $w$ with incoming gradient $g$, the gradient for its scores is $w \odot (g - \sum_j g_j w_j)$.
- A residual connection adds the gradient of its two paths. A token id that appears many times adds up all of its gradients, so the code uses `np.add.at`.

**Why it is optimal:** The model must output $B \cdot T \cdot V$ scores, so any method needs at least that much work for the output. The masked pass produces all of them in one run, and it removes the factor of about $T$ that the prefix method repeats. I do not claim that attention itself is optimal. Recurrent and state-space models handle a window in time linear in $T$, and they trade that for a different way of using context.

**Complexity:** Let $D$ be the width and $L$ the number of blocks.

- **Time per batch:** $O(L B (T^2 D + T D^2) + B T D V)$. The backward pass has the same order as the forward pass.
- **Memory:** The attention weights take $O(L B H T^2)$, the other activations take $O(L B T D + B T V)$, and the parameters take $O(V D + T D + L D^2)$. Adam keeps two more numbers per parameter.
- **Dataset:** The tokens are stored once, so memory is $O(N)$. Storing every window would take $O(NT)$.

**Variants:**

- **Documents of different lengths:** `pad_documents` pads on the right and sets the unused targets to -100. The causal mask already stops real tokens from seeing filler on their right, so this case needs no extra attention mask. The filler positions still cost compute. Left padding does need a mask, and its position numbers must be shifted too.
- **Text generation:** `generate` runs the model on the last `block_size` tokens, reads only the scores of the last position, and appends one token. It costs one full forward pass per new token. For sampling, divide the scores by the temperature before the softmax. A lower temperature makes the likely tokens more likely.

**Follow-ups:**

1. **Checks before a long run:** First, print the shapes. Second, compare the first loss with $\ln V$, since a fresh model should guess almost uniformly. In my run with 14 characters, the first loss was 2.645 and $\ln 14$ is 2.639. Third, train on one batch until its loss is near 0. Give the rows different first tokens, because two rows with the same prefix and different targets have a loss floor above 0. Fourth, change a later token and confirm that earlier scores stay the same. Last, confirm that every parameter gets a gradient.
2. **A loss that falls too fast:** I suspect a leak of the target. The usual causes are a missing mask, a mask that is off by one column, or targets that equal the inputs because nobody shifted them. In the last case the model only learns to copy. A second shift is a different bug: the model then learns to predict two tokens ahead, and the loss looks plausible but stays higher. Very repetitive text can also give a low loss, so I look at the data as well.
3. **Splitting the data:** I split the token stream first and cut windows afterwards. With a stride of 1, neighboring windows share almost all of their tokens, so a random split of windows puts nearly the same text on both sides. For documents, I split by document and remove duplicates. I report the mean loss per token and the perplexity, which is $e^{\text{loss}}$ when the loss is in nats. Perplexities from different tokenizers cannot be compared directly.
4. **Billions of tokens:** I tokenize once, store the ids in a binary file, and read it through a memory map. Each sample is then one small read. I draw random window starts, or I use a stride of `block_size` so that an epoch reads each token about once. With several GPUs, each process needs its own part of the data. With several loader workers, an `IterableDataset` must also split the work, or each worker yields the same samples.
5. **Out of memory:** I first lower the batch size and add up gradients over several small batches before each step. Each small loss must be divided so that the total equals the mean over all targets. When the batches hold different numbers of real targets, a plain average of the losses is slightly wrong. Next I use mixed precision, then `F.scaled_dot_product_attention`, whose memory-saving kernels do not store the $T \times T$ weights. Activation checkpointing trades extra compute for memory. A shorter window also helps, but it changes the task.
6. **Faster generation:** I cache the keys and values of past tokens. Each new token then needs one query against the cache, so its attention cost drops from $O(T^2 D)$ to $O(T D)$. The cache takes $O(L T D)$ memory for each sequence. With learned positions, a full window is a problem: once the window slides, every token gets a new position and the cache is no longer valid. Rotary positions avoid most of that problem. Batching requests and speculative decoding come next.
7. **A lower validation loss:** I first ask whether the model underfits or overfits. If both losses are high, I make the model larger, train longer, and tune the learning rate with a warmup and a decay. If only the validation loss is high, I add data, dropout or weight decay, or I stop earlier. Sharing the weights of the token embedding and the head saves $VD$ parameters, and it often helps small models. I change one thing at a time and compare several seeds.

**Pitfalls:**

- **Two shifts or none:** Some libraries shift the labels inside the model. If the dataset shifts them as well, the model learns the wrong task and no error appears.
- **Window count:** `len(tokens) - block_size + 1` gives a last window without a final target.
- **No index check:** Slicing past the end returns a short chunk with no error. A plain `for x, y in dataset` loop ends only on `IndexError`, so without the check it never stops. `DataLoader` hides this, because its sampler uses `len`.
- **Softmax before the loss:** `F.cross_entropy` expects raw scores. An extra softmax still trains, but badly.
- **Wrong axis:** `F.cross_entropy` wants the classes on axis 1. Passing `(B, T, V)` scores with `(B, T)` targets either fails or compares the wrong axes. Flattening avoids the problem. `view` after a `transpose` also needs `contiguous()`, or `reshape`.
- **Gradients that pile up:** Without `zero_grad`, every step adds to the old gradients.
- **Missing positions:** Without position embeddings, a single masked attention block cannot tell the order of the earlier tokens apart. One test swaps two earlier tokens to check this.
- **The mask as a plain attribute:** A plain tensor stays on the CPU when the model moves to a GPU. `register_buffer` fixes that.
- **Mode:** After evaluation, call `model.train()` again if the model has dropout.
- **Negative labels in NumPy:** A label of -1 silently picks the last class. The code rejects every bad label except -100.

**How to say it in the interview:**

1. "I will read the whole repository first and write down the shape at each step: ids are `(B, T)`, hidden states are `(B, T, D)`, and scores are `(B, T, V)`."
2. "The data comes first. I cut chunks of `block_size + 1` tokens, so the targets are the inputs moved by one. I will print one pair to confirm it."
3. "I will build the smallest model that can use context: embeddings, one masked attention block and a linear head. The mask lets one pass train all positions."
4. "Before the loop, I check that the first loss is close to $\ln V$. Then I write the loop: forward, clear gradients, backward, clip, step."
5. "Now I overfit one batch. If the loss does not approach 0, there is a bug, and I check the shift, the mask and the learning rate in that order."
6. "Last, I add evaluation on held-out text and greedy generation. With more time I would add a learning rate schedule, mixed precision and a key-value cache."

With 60 minutes, a working simple model beats an unfinished large one. I would get the data, the loss and the loop running with only embeddings and a linear head, and then add attention.
