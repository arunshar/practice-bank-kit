# a048: solution

The real notebook is not known. This page solves the bank's reconstruction, and the talk track starts with the questions that would settle the real task.

**Clarifying questions:**

- Does each reward belong to a completion, a step or a token?
- Does "process reward" mean a reward for each reasoning step, or do you only mean how raw rewards are processed?
- What does "shape reward" mean here? It could mean potential-based shaping, a weighted sum of several terms, or an array of a given shape.
- Is the standard deviation the population or the sample version, and where does epsilon go?
- Do I sum or average over tokens, and what does a completion with no valid tokens get?
- Does every prompt have the same number of completions?

**Brute force:** Loop over prompts, completions and tokens in Python. Parts 1, 2 and 4 take $O(BGT)$ steps or fewer that way, but each step is a slow Python operation. The direct version of Part 3 adds up all later steps again for each token, so it takes $O(BGT^2)$. The test file contains these loops and compares them with the NumPy code.

**Optimal approach:** The key insight is that every part is a masked reduction over the right axis, followed by broadcasting.

1. **Aggregate:** Write zeros over the padding with `np.where`, then sum over the token axis. For the mean, divide by the number of valid tokens.
2. **Normalize:** Reduce over the group axis with `keepdims=True`. The mean then has shape `[B, 1]` and broadcasts over `[B, G]`, so prompts never mix.
3. **Process rewards:** Pool the step rewards over the completion and token axes together, because all steps of a prompt share one mean and one standard deviation. Then each token needs a suffix sum of the normalized rewards. Reverse the token axis, take a running sum, and reverse it back.
4. **Shaping:** Walk from the last token to the first and carry the potential of the next valid token. Each step handles all completions at once. The carried value starts at 0, which is the potential of the finished text.

The core of Part 2 is short enough to write from memory:

```python
centered = r - r.mean(axis=1, keepdims=True)
advantage = centered / (r.std(axis=1, keepdims=True) + epsilon)
```

`solution.py` adds input checks and an exact zero for constant groups.

The rule in Part 3 is the process-supervision form that I remember from the original GRPO paper. I wrote it from memory and did not check the paper for this entry, so confirm it before you quote it as the paper's rule.

**Why it is optimal:** Each valid score can change the output of Part 1 by itself. A method that skips one valid score gives the same answer for two inputs with different sums, so it is wrong on one of them. The mask decides which scores are valid, so it must be read too, and a full mask forces $\Omega(BGT)$ work. The same argument holds for Part 2 with $BG$ rewards and for Parts 3 and 4 with $BGT$ entries. The code matches these bounds.

**Complexity:** Parts 1, 3 and 4 take $O(BGT)$ time. Part 2 takes $O(BG)$ time. Parts 3 and 4 return $O(BGT)$ numbers, and all parts use working arrays of the size of their input.

**Variants:**

1. **Flat batch:** `np.unique(..., return_inverse=True)` renames the ids to $0, \dots, K-1$, and `np.bincount` with weights gives the sum per group. This takes $O(N \log N)$ time because `np.unique` sorts. A dictionary from id to group number would give expected $O(N)$ time, but it runs a Python loop.
2. **Several reward terms:** `np.einsum("k,kbg->bg", weights, components)` gives the weighted sum in $O(KBG)$ time. Check the scale of each term, because the term with the largest spread inside a group controls the ranking.
3. **Completion value on every token:** `advantages[..., None]` has shape `[B, G, 1]`, and `np.where(mask, ..., 0.0)` broadcasts it over the tokens. In plain GRPO every token of a completion gets the same advantage.
4. **The loss:** Compute the ratio as `exp(new - old)`, take the smaller of the plain and clipped values, and average within each completion first. For $A \ge 0$ that minimum is $A \min(\rho, 1+c)$, and for $A < 0$ it is $A \max(\rho, 1-c)$. The code uses this form, because an overflowed ratio times a zero advantage would give `NaN`. Long completions then count as much as short ones. The code returns a number only. Training needs an autograd library, where the advantages and the old log-probabilities are constants with no gradient.

**Follow-ups:**

1. **Effect of shaping:** It changes nothing at that level. The potential terms telescope, so the shaped rewards of one completion sum to $\sum_t r_t - \Phi_0$. Here $\Phi_0$ scores the prompt alone, and it is the same for every completion of that prompt. The group mean removes it. A test confirms this. The result needs $\gamma = 1$, summed rewards, at least one valid token per completion, and one shared $\Phi_0$. Mean reduction breaks it, because $\Phi_0$ is divided by different lengths. Shaping can still help when each token gets its own reward-to-go, since the credit then moves to earlier tokens.
2. **No signal:** Every advantage is 0, so the clipped term gives no gradient for that prompt, and only a KL term remains. This happens when a prompt is too easy or too hard. I would track the share of constant groups. I would then sample more completions, choose prompts of medium difficulty, or add a finer reward such as step scores.
3. **Sum or mean:** With a sum of positive token scores, a longer completion collects more reward, so the model may learn to write more. With negative scores it may learn to stop early. A mean removes the direct link to length, but the model can then add easy high-scoring tokens to raise the average. I would log length next to reward in either case.
4. **Why no critic:** The group mean is the baseline, so there is no value network to train or store. The cost is several samples per prompt. The baseline is also noisy for small groups, and in the plain form it gives one number per completion, so it does not say which token helped.
5. **Many machines:** The mean and the standard deviation must cover the whole prompt group. Either keep each group on one worker, or share the rewards before you normalize. An all-reduce of the count, sum and sum of squares per prompt also works, but subtracting two large numbers loses precision when the rewards have a big offset. Rewards are small, so gathering them is the simpler choice.

**Pitfalls:**

- Reducing over the whole array, or over axis 0, mixes unrelated prompts. Easy prompts then look good and hard prompts look bad.
- `scores * mask` keeps a `NaN` in the padding, because `NaN * 0` is `NaN`. Use `np.where`.
- `scores.mean(axis=-1)` divides by `T`, so padding lowers the reward.
- Epsilon does not fully protect a constant group. Ten equal rewards of 123456789.123 have a computed mean that is slightly off. The plain formula then gives an advantage of about 0.6 to all of them. The code compares the smallest and the largest reward and returns an exact 0.
- PyTorch's `std` uses the sample version by default, and NumPy's uses the population version. The sample version divides by $G - 1$, so a group of one gives `NaN`.
- In Part 3, a step that ends at token $t$ counts for token $t$. An exclusive running sum loses it.
- A mask that holds 2 or -1 passes silently after a cast to `bool`, so the code rejects it.
- In the loss, the clipped value must multiply the advantage before the minimum is taken. A minimum over the ratios alone is wrong when the advantage is negative.

**How to say it in the interview:**

1. "First I want to know the level of each reward, because completion, step and token rewards need different aggregation. I also want to check what you mean by shape reward."
2. "I will write down the shapes: B prompts, G completions, T tokens, and a mask. I reduce tokens under the mask first, then I normalize over the group axis only."
3. "The group mean acts as the baseline, so GRPO needs no value network. I use the population standard deviation and add epsilon. A group with equal rewards gets zero."
4. "For process rewards, I pool all the step rewards of a prompt, normalize them, and give each token the sum of the steps that end at or after it. That is a reversed running sum."
5. "For shaping, I add gamma times the next potential minus the current one. With gamma 1 and summed rewards it cancels inside the group, so it only matters when tokens get their own reward-to-go."
6. "I test equal rewards, one completion, two prompts with different offsets, padding with NaN, and an empty completion. Then I compare against a loop version on random inputs."
