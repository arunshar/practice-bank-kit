# p103: solution

**Clarifying questions:**

- Do I see each record once, or can I replay the stream?
- Is it one label per record, and is the set of classes fixed?
- Is the vocabulary known ahead of time, and what memory limit applies?
- May I use NumPy?
- Which number should I report, and how often?

**Brute force:** Keep every record. When a new one arrives, rebuild the vocabulary and retrain on all records from scratch. With $n$ records of $T$ tokens, $D$ dimensions and $C$ classes, one retraining epoch costs $O(n(TD + DC))$. The whole stream then costs $O(n^2(TD + DC))$ and memory grows with $n$. It also breaks the rule against reading the corpus first.

**Optimal approach:** Update the model once per record and then drop the record.

The key idea is to hash each token into one of $V$ buckets. The table size is then fixed before the first record arrives. A new word needs no vocabulary step, because it already has a bucket.

The forward pass is

$$x = \frac{1}{T}\sum_{i=1}^{T} E_{t_i}, \qquad z = W^\top x + b, \qquad p = \mathrm{softmax}(z), \qquad L = -\ln p_y .$$

The backward pass has four lines. Let $g = p - \mathrm{onehot}(y)$.

$$\frac{\partial L}{\partial b} = g, \qquad \frac{\partial L}{\partial W} = x g^\top, \qquad \frac{\partial L}{\partial x} = W g, \qquad \frac{\partial L}{\partial E_k} = \frac{\mathrm{count}_k}{T}\, W g .$$

Compute $Wg$ with the old $W$, before the step changes $W$.

My code stores a token vector only after a step touches it. An untouched bucket gets the same starting vector every time from a generator seeded with `seed` and the bucket. This keeps plain Python fast. In an interview with NumPy, allocate the dense $V \times D$ array.

**Why it is optimal:** The claim is limited to this exact model and update. A step must read the whole text. It changes up to $DC$ weights in $W$, $C$ biases and $\min(T, V) \cdot D$ numbers in the table. Each changed number needs at least one write. Hashing and pooling read the $T$ tokens in $O(TD)$, and the head costs $O(DC)$. The stored model has a fixed size, so it does not depend on the number of records.

This argument does not say that the model is the most accurate one.

**Complexity:**

- **Time per record:** $O(L + TD + DC)$, where $L$ is the length of the text. `predict` has the same bound.
- **Model memory:** $O(VD + DC)$. The lazy table holds less until buckets are touched.
- **Extra memory per record:** $O(L + TD + DC)$.

**Variants:**

- **Adagrad:** Keep a sum of squared gradients $S$ for every parameter and divide the step by $\sqrt{S}$. Rare words keep large steps, and frequent words settle down. Sum the gradient of a repeated token first, then square it. It doubles the parameter memory.
- **TF-IDF pooling:** Keep $N$ and a document count per bucket. The weights are $\mathrm{idf}/\sum \mathrm{idf}$ over the token occurrences, so repeats give the term frequency. The gradient of $E_k$ uses the same weights. Update the counts after the step.
- **Hashed bigrams:** Append the pair keys to the feature list. Nothing else changes. The model now sees some word order.
- **Multi-label:** Replace softmax with one sigmoid per class. The gradient at the scores is still $p - y$. A stable form of the loss per class is $\max(z, 0) - zy + \ln(1 + e^{-|z|})$.
- **Growing label set:** Add a zero column to $W$ and a zero to $b$ for each new label. `OpenLabelClassifier` does this. Old scores stay the same, but old probabilities drop because softmax now has one more term.

**Follow-ups:**

- **Online versus batch training:** Batch training shuffles a fixed data set and passes over it many times. Online training takes each record in arrival order, usually once. It can follow drift in the data. It is also noisier, and a run of one class can pull the model toward that class. A small replay buffer or mini-batches reduce this.
- **Vocabulary growth and unseen tokens:** Hashing gives every token a bucket. An unseen token in an untouched bucket has a random vector that carries no signal. It can dilute the average. The other option is a dictionary that grows, with a count threshold or eviction to bound memory.
- **Hash collisions:** Two words in one bucket share a vector. With $n$ distinct tokens, a given token shares its bucket with probability about $1 - e^{-(n-1)/V}$. For $V = 32768$, this is about 26% at $n = 10{,}000$ and about 78% at $n = 50{,}000$. The source calls collisions rare at this size, and that holds only for a small vocabulary. Raise $V$, or use two hash functions and combine the two vectors.
- **Evaluation without a held-out set:** Score each record before training on it. This is called progressive (or prequential) validation. Report log loss and accuracy. An average since the start hides recent changes, so also report a sliding window. Compare with a baseline that predicts the running class frequencies.
- **Drift (my addition):** Watch the windowed loss. Keep the learning rate from decaying to zero. Adagrad's sum only grows, so RMSProp or a reset may suit a drifting stream.
- **Class imbalance (my addition):** Report recall for each class. Weight the loss of rare classes, and check calibration after you do.

**Pitfalls:**

- `hash()` of a string changes between Python processes by default. The source code uses it and calls it stable. A saved model would then look up the wrong rows. Use a fixed digest, as `hashlib` gives.
- In NumPy, `E[ids] -= step` applies only one update for a repeated id. `np.add.at(E, ids, -step)` adds them all.
- Updating $W$ before computing $Wg$ gives a wrong embedding gradient.
- With $W = 0$, the first step gives the token vectors a zero gradient. This is expected, and they start to move once $W$ is not zero.
- The source adds $10^{-12}$ inside the log. That caps the reported loss near 27.6. Computing the log-softmax directly has no cap.
- Exponentials overflow on large scores. Subtract the largest score first.
- A negative label would index from the end of a list without an error. Check the range before any state changes.
- An empty text divides by zero if the average is not guarded.
- A regex such as `[^\W_]+` cuts words at combining marks, so Hindi words split into pieces. Say so, and name a language-aware tokenizer for real data.

**How to say it in the interview:**

1. "I will assume one pass, a fixed set of classes and a fixed memory budget. Please correct me."
2. "I hash tokens into a fixed table, so I never need the vocabulary up front. The cost is collisions."
3. "A document is the average of its token vectors, followed by a linear layer and softmax. This ignores word order."
4. "The gradient at the scores is $p - y$. I compute all gradients from the old weights, and repeated tokens add up."
5. "`observe` returns the loss from before the update, so the stream itself is my evaluation set."
6. "Each record costs $O(TD + DC)$, and the model is $O(VD + DC)$. Next I would try Adagrad, then TF-IDF weights, then bigrams, and measure each one."
