# o037 solution: Cross-entropy loss with masking and label smoothing

**Clarifying questions:**

- Are the inputs logits or probabilities? I assume logits.
- Does a mask value of 1 mean "count" or "skip"? I assume "count".
- Does the mean divide by the counted positions or by the batch size? I assume counted positions.
- What should a fully masked batch return? I return 0.0 and mention that PyTorch returns nan.
- Does label smoothing share its mass among all classes or only the other classes? I default to all classes.

**Brute force:** Compute `p = exp(z) / sum(exp(z))`, then return `-log(p[t])`, with a Python loop over positions. This takes $O(NK)$ time for $N$ positions, so the arithmetic count is already fine. The loop is slow, and the numbers fail. In float64, `exp(1000)` is infinite, so the ratio is nan. A probability can also round to 0, and then its logarithm is negative infinity although the true loss is finite.

**Optimal approach:** Never form the probabilities. Work with their logarithms from the start:

$$\ln p_c = (z_c - m) - \ln \sum_j e^{z_j - m}, \qquad m = \max_j z_j$$

Subtracting the maximum $m$ does not change the answer, because the factor $e^{m}$ cancels. Every exponent is now at most 0, so `exp` cannot overflow. This is the log-sum-exp trick.

The code adds one refinement. The largest term of the sum is exactly 1, so the code adds the other terms separately and calls `log1p` on that rest. When the model is very confident, the rest may be about $10^{-18}$, and `log(1 + rest)` would round to 0. The example `[0, -40]` shows this case. Production libraries usually skip this step, so offer it as an extra.

The steps are:

1. Validate the shapes, and select the counted positions first.
2. Compute the log-probabilities of the selected rows.
3. Build the target distribution $q$, which is one-hot or smoothed.
4. Sum $-q_c \ln p_c$ over the classes, and skip every class with $q_c = 0$.
5. Reduce over the counted positions.

**Why it is optimal:** Changing any one logit of a counted row changes $\sum_j e^{z_j}$, and that changes the loss in exact arithmetic. A correct algorithm must therefore read every logit of every counted row. That is $\Omega(MK)$ work for $M$ counted positions, and step 2 meets this bound. Reading the mask adds $O(N)$.

**Complexity:** For logits that are already a float64 array, time is $O(N + MK)$ and extra memory is $O(N + MK)$. Any other input is converted first, which reads and stores all $NK$ values. The gradient and the `"none"` output add an array of their own size.

**Variants:**

- **Smoothing over all classes:** The target gets $1 - \varepsilon + \varepsilon / K$ and every other class gets $\varepsilon / K$. The loss is also $(1 - \varepsilon)(-\ln p_t) + \varepsilon \cdot \frac{1}{K} \sum_c (-\ln p_c)$. This form needs only the target's log-probability and the row mean, so it avoids building $q$. I build $q$ because the same code then serves both modes, the gradient and the KL check.
- **Smoothing over the other classes:** The target gets $1 - \varepsilon$ and every other class gets $\varepsilon / (K - 1)$. Mode `"all"` with $\varepsilon$ equals mode `"others"` with $\varepsilon (K - 1) / K$. The two modes are one family with different names for the strength, and a test checks this.
- **Ignore index:** `mask_from_ignore_index` turns the special label into an ordinary mask. The mask must be applied before labels are used as indices, because -100 may be a legal negative index in NumPy.

**Follow-ups:**

1. **Link to KL divergence:** Expanding the definition gives $H(q, p) = H(q) + \mathrm{KL}(q \,\|\, p)$. The entropy $H(q)$ does not depend on the model, so both losses have the same gradient and the same minimizer. For a one-hot target, $H(q) = 0$ and the two are equal. For a smoothed target, the lowest possible loss is $H(q)$, which is above zero. In distillation, the teacher gives $q$, and the same identity holds as long as the teacher is fixed. The direction matters: $\mathrm{KL}(q \,\|\, p)$ punishes the model for giving low probability to classes that the target supports.
2. **Why cross-entropy:** Minimizing it is the same as maximizing the likelihood of the labels under the model. It is convex in the logits. Its gradient is $p - q$, so a confident wrong answer still gets a strong signal. Squared error after a softmax has a gradient that nearly vanishes in that case.
3. **Effect of label smoothing:** With one-hot targets the loss approaches 0 only as the logit gap grows without limit. With mode `"all"` and $\varepsilon > 0$, the best gap is finite and equals $\ln\frac{1 - \varepsilon + \varepsilon/K}{\varepsilon/K}$. This limits overconfidence and often improves calibration. It can hurt when you need the model's own likelihoods. It can also make a teacher worse for distillation, because it removes some information about which wrong classes are similar. Report validation loss without smoothing, because smoothed losses with different $\varepsilon$ are not comparable.
4. **Gradient:** For one position, $\partial L / \partial z_c = p_c - q_c$. The mean divides this by the number of counted positions, and masked rows get zero. Each row sums to zero, because $p$ and $q$ both sum to 1. The tests compare it with central finite differences.
5. **Several devices or micro-batches:** Return the loss sum and the count from each part. Add all sums and all counts, then divide once. An average of the per-part means gives too much weight to parts with few counted positions. For gradients, scale each part's summed loss by the global count, and check whether the framework already averages across devices.
6. **Large vocabularies:** Select the counted positions before the output projection, so the logits for padding are never made. Process positions in chunks, and recompute each chunk during the backward pass instead of storing its logits. Use the closed form for smoothing so that no second $M \times K$ array is needed. With the vocabulary split across devices, get the maximum and the sum of exponentials with all-reduce operations.
7. **Sanity checks:** A model with nearly equal logits should start with a loss near $\ln K$. For $K = 50{,}000$ that is about 10.8. A much larger value suggests badly scaled initial logits. A value far below it suggests that the labels leak into the inputs. Next, overfit one small batch and watch the loss fall toward 0, or toward $H(q)$ with smoothing. The exponential of the unsmoothed mean loss is the perplexity.

**Pitfalls:**

- Multiplying by the mask does not remove a bad position, because `nan * 0` is nan. Select the rows instead.
- `mean()` over the masked array divides by all positions, so the loss then depends on the amount of padding.
- A label of -1 silently picks the last class. The code raises `ValueError`.
- `log(softmax(z) + 1e-12)` hides the failure and gives a wrong value. For logits `[1000, 0]` and target 1, it caps the loss near 27.6, but the true loss is 1000.
- A zero target weight times an infinite log-probability is nan. The code skips zero weights.
- `keepdims=True` matters in the row maximum and the row sum. Without it, a square batch can broadcast along the wrong axis with no error.
- For next-token prediction, shift the labels by one position, and shift the mask with the labels.
- The code rejects infinite logits at counted positions. If the model uses negative infinity to forbid a class, mode `"all"` would give infinite loss, so smooth only over the allowed classes.

**How to say it in the interview:**

1. "I will first confirm the shapes, the meaning of the mask, and that the inputs are logits."
2. "The direct formula overflows, so I will compute log-probabilities after subtracting the row maximum. I will test it with logits of 1000."
3. "For masking, I select the counted rows and divide by their number. I will agree on the result when nothing is counted."
4. "Label smoothing only changes the target distribution, so the loss code stays the same. I will state which of the two forms I use."
5. "Cross-entropy equals the target entropy plus the KL divergence. The entropy is constant, so the gradients match, and smoothing raises the lowest possible loss."
6. "I will finish with the gradient $p - q$, a finite-difference check, and the $\ln K$ check for the first training step."
