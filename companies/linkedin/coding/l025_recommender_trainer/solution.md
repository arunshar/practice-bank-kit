# l025 solution: Text-embedding recommender training pipeline

**Clarifying questions:**

- Which methods need real code, and which can stay as pseudocode? The report says that this was unclear and changed during the hour, so ask it first.
- May I use NumPy or PyTorch, or should the MLP use plain Python?
- Are the text embeddings frozen, or do we train the text model too?
- What is the embedding size, and does all of the data fit in memory?
- What should happen when an interaction names a member or an item that is not in the files?
- Can the same member and item appear more than once, with different labels?
- Is the goal a click probability or only a ranking? This decides the metric.

I write $N$ for the interactions, $M$ and $K$ for the distinct members and items in them, $d$ for the embedding size, $h$ for the hidden size and $E$ for the epochs. The files hold $P$ profiles and $Q$ items.

**Brute force:** For each interaction, scan the profile list and the item list, then embed both texts. This costs $O(N(P + Q))$ comparisons and $2N$ embedded texts. The embedding calls dominate, because each one is a pass through a language model. A member with 500 interactions is embedded 500 times.

**Optimal approach:**

1. **Load:** Read the profiles and items into dictionaries keyed by ID. Map the labels to 1 and 0, and reject anything else.
2. **Join:** Walk over the interactions once and look up both IDs. Build the rows, labels and pairs from the same filtered list, so they cannot get out of step.
3. **Embed:** Collect the distinct texts, embed each one once in batches, and store the vectors by text. Then place the member vector and the item vector side by side.
4. **Split:** Divide the distinct (member, item) pairs into training and validation. Only then compute the mean and standard deviation of each column, from training rows only.
5. **Train:** For each batch, start with zero gradients, run forward, compute the loss, run backward and update. After each epoch, measure both losses with the forward pass only.

The key insight is that the interactions are many, but the texts behind them are few. The slow work should follow the number of distinct texts and not the number of rows.

The hidden layer matters for a second reason. A linear model on side-by-side vectors gives the score $u \cdot m + v \cdot i + b$. For a fixed member, the term $u \cdot m + b$ is the same for every item. Every member would therefore see the same item order, so nothing would be personal. The hidden layer mixes the two halves and removes this limit.

**The gradients:** For one row, let $a = W_1 x + b_1$, $H = \tanh(a)$, $z = w_2 \cdot H + b_2$ and $p = \sigma(z)$. The loss is $-y \ln p - (1-y)\ln(1-p)$. The derivatives follow from the chain rule, starting at the output.

$$\frac{\partial L}{\partial z} = p - y, \qquad \frac{\partial L}{\partial w_2} = (p - y)H, \qquad \frac{\partial L}{\partial b_2} = p - y$$

$$\frac{\partial L}{\partial a} = (p - y)\, w_2 \odot (1 - H \odot H), \qquad \frac{\partial L}{\partial W_1} = \frac{\partial L}{\partial a}\, x^\top, \qquad \frac{\partial L}{\partial b_1} = \frac{\partial L}{\partial a}$$

For a batch, average these over the rows. The loss itself uses the stable form $\max(z, 0) - zy + \ln(1 + e^{-|z|})$, which never takes the log of 0.

If NumPy is allowed, the whole step fits in ten lines. I checked it once against `solution.py` on random input with 7 rows, and the largest difference was below $10^{-15}$.

```python
def loss_and_gradients(X, y, W1, b1, w2, b2):
    n = len(y)
    H = np.tanh(X @ W1.T + b1)                 # (n, h)
    z = H @ w2 + b2                            # (n,)
    loss = np.mean(np.maximum(z, 0) - z * y + np.log1p(np.exp(-np.abs(z))))
    p = 0.5 * (1 + np.tanh(z / 2))             # sigmoid without overflow
    delta = (p - y) / n                        # (n,)
    back = np.outer(delta, w2) * (1 - H ** 2)  # (n, h)
    return loss, back.T @ X, back.sum(axis=0), H.T @ delta, delta.sum()
```

**Why it is optimal:** This claim covers feature preparation only.

- **Embedded texts:** The model is a black box. If a needed text is never sent, its vector could be anything, so the matching row cannot be known. Every distinct needed text must therefore be sent at least once, and this code sends it exactly once.
- **Row building:** The output holds $2dN$ numbers, so writing it takes at least that many steps. The join adds $O(1)$ expected time per row.
- **Training:** I make no such claim here. The cost per epoch is what this network needs, but another model or optimizer may reach the same loss sooner.

**Complexity:**

| Step | Time | Extra space |
|---|---|---|
| Load | linear in the file sizes | linear in the file sizes |
| Join and rows | $O(N d)$ expected | $O(N d)$ |
| Embedding | at most $M + K$ texts | $O((M + K) d)$ |
| Training | $O(E N d h)$ | $O(N d)$ for scaled rows, $O(d h)$ for the model |

The rows can be large. If memory is short, store two integers per row that point into the member and item vectors, and build each batch when it is needed.

**Variants:** The source lists no variants.

**Follow-ups:**

1. **MLP by hand:** The class `MLP` in `solution.py` has the forward pass, the loss, the gradients and the update. The formulas are above. Start the weights with small random values. If all hidden units start equal, they get equal updates and stay equal. With all weights at 0, both layers also block each other, so only the output bias learns.
2. **Checking the gradients:** Move one parameter by $\pm\epsilon$ and compare $(L(\theta + \epsilon) - L(\theta - \epsilon)) / 2\epsilon$ with the computed derivative. The tests do this for every parameter of 15 small networks. Then check that one small step lowers the loss on a fixed batch, and that the model can fit four rows almost perfectly.
3. **Serving many items:** This model must run once per pair, which is too slow for millions of items. Use two stages. First, train a two-tower model whose score is a dot product of a member vector and an item vector. Its item vectors can be stored in an approximate nearest-neighbor index. Then use this MLP to rank the few hundred items that come back. The item embeddings are computed offline in both stages.
4. **Split for real logs:** Split by time, so that training uses earlier events and validation uses later ones. A random split lets the model learn from the future. If the model must work for unseen members, also hold out whole members and report that result separately. The logs should store the profile as it was at the time of the event.
5. **Few clicks:** Log loss still works with rare clicks, so first check that there is a problem. If training is too slow, keep all clicks and only a fraction $r$ of the skips. The model then overstates the odds by a factor of $1/r$, so add $\ln r$ to the logit to correct it. Report log loss, a calibration plot and the area under the precision-recall curve. Accuracy says little here, because always answering "skipped" scores high.
6. **New members and items:** The features come from text, so a new entity gets a vector as soon as it has text. An empty profile needs a fallback, such as popular items. Give new items some exploration traffic, because the model learns only from items that were shown. Clicks also depend on the position on the page, so log the position and add it as a training feature.
7. **Fine-tuning the text model:** Stored vectors go stale after every update, so the text model must run inside the training step. Use a much smaller learning rate for it than for the MLP, or train only small adapter layers. Start from the frozen version, because it is the baseline that must be beaten.

**Pitfalls:**

- Dropping a row with an unknown ID from the features but not from the labels shifts every later label by one row. The code keeps one list of events until the end.
- Fitting the scaling before the split leaks validation data into training. The tests change the validation rows and check that the model stays the same.
- A repeated interaction on both sides of the split makes validation look better than it is.
- Mapping every label other than `clicked` to 0 hides bad data. Raise an error.
- `math.log(sigmoid(z))` fails for a large negative logit. Compute the loss from the logit.
- The vectors from `generate_embeddings` must have the same order as the texts. Check the count too.
- A column with one constant value has a standard deviation of 0. The code divides by 1 in that case.
- In Python, `True`, `1` and `1.0` are the same dictionary key. A lookup alone would accept `True` as member 1, so the code checks the type of every ID first.
- Forgetting to divide by the batch size makes the step size depend on the batch size.
- This class accepts `llm` in the initializer. Loading `LocalLLM` inside the class would make every test need a real model.

**How to say it in the interview:**

1. "The specification is open, so let me confirm which methods you want as real code. I plan to sketch the loader and write the features and the MLP in full."
2. "I index profiles and items by ID. I turn each profile into text with one fixed layout, and I map clicked to 1 and skipped to 0."
3. "Embedding is the slow step. I embed each distinct text once, in batches, and then join the vectors to the interactions."
4. "I split by distinct member and item pairs before I fit any scaling, so nothing leaks into validation."
5. "The model is one tanh layer and one logit with binary cross-entropy. The output error is $p - y$, and I pass it back through the hidden layer."
6. "I would test this with finite differences, one small step that lowers the loss, and a four-row batch that the model should fit. For real traffic I would split by time and put a two-tower retrieval stage in front."
