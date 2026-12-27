# a082: Bayesian classifier with decisions under different scenarios, solution

The source gives one sentence about this question. The exact problem, the examples and the follow-ups were built for this bank.

**Clarifying questions:**

- What are the labels and the features, and are the features categorical, numeric or mixed? I will start with categorical ones.
- What does "scenario" mean here? I will assume that a scenario changes the costs, the base rates, or both.
- Which actions exist? There may be a third one, such as human review, and then there are more actions than labels.
- Does live traffic have the same class shares as the training data?
- Can a feature be missing, or take a value that training never showed?
- Do you need only the label, or real probabilities? Decisions with costs need probabilities.

**Brute force:** For each query, scan the raw training rows again for each label and each feature, count the matches, and multiply the fractions. With $n$ rows, $d$ features and $C$ labels, one query costs $O(C\,n\,d)$. Finding the number of distinct values adds $O(n\,d)$, or more if it is repeated for each label. The tests use this method with exact fractions as the reference answer.

**Optimal approach:** The key insight is that learning and deciding are two separate steps.

1. **Count once:** The model needs only counts, so one pass over the data is enough. Store the rows per label, the present values per label and feature, and the count of each value.
2. **Score in logs:** For a row, compute one number for each label:

   $$\ell_c = \sum_{j \text{ present}} \log P(x_j \mid c)$$

3. **Add the prior and normalize:** The score is $s_c = \ell_c + \log \pi_c$. The posterior is $e^{s_c - m} / \sum_k e^{s_k - m}$ with $m = \max_k s_k$. Subtracting $m$ makes the largest term 1, so the sum cannot underflow to zero.
4. **Minimize expected cost:** For each action $a$, compute $R(a) = \sum_c P(c \mid x)\, L(a, c)$, where $L$ is the cost table. Take the smallest.

The scenario never changes $\ell_c$. New priors change step 3 and new costs change step 4. So `decide_scenarios` computes $\ell_c$ once and reuses it for every scenario.

**Example by hand:** For `("mobile", "repeat")` the products are 4/49 and 3/25. Their ratio is 100 to 147, so the posterior is 100/247 and 147/247. Refusing costs 0.4049 with balanced costs, but it costs 5 × 0.4049 = 2.02 in the protect scenario. The click is still probably invalid there, and the right action is to charge anyway.

**Why it is optimal:** There are two separate claims.

- **The decision rule:** The average cost of any rule $\delta$ is $E_x\big[\sum_c P(c \mid x)\, L(\delta(x), c)\big]$. The inner sum depends only on the action chosen for that $x$. Picking the smallest inner sum for each $x$ therefore gives the smallest average. This proof needs the true posterior. With an estimated posterior, the rule is optimal only for the model.
- **The running time:** Training must read every cell, because changing one cell can change a count and so change a posterior. That takes at least $n d$ steps, and the code uses expected $O(nd)$.

**Complexity:** Let $S$ be the number of scenarios and $A$ the number of actions in each one. Hash operations count as $O(1)$ on average.

| Step | Time | Extra memory |
|---|---|---|
| `fit`, or `update` with $n$ new rows | $O(n d + C d)$ | up to $O(n d)$ distinct counts, plus $O(C d)$ |
| `posterior` | $O(C d)$ | $O(C)$ |
| `decide_scenarios` | $O(C d + S A C)$ | $O(S + A + C)$ |

Since each label has at least one row, $C \le n$ after training from scratch, and `fit` is $O(nd)$ for $d \ge 1$.

**Variants:**

- **More data arrives:** The counts are sums, so `update` adds to them and gives the same model as one `fit`. The vocabulary size $V_j$ is read at prediction time, because a new value changes the denominator for every label.
- **Two labels and two actions:** Flagging costs $(1-p)\,c_{FA}$ and ignoring costs $p\,c_{MISS}$. They are equal at

  $$p^* = \frac{c_{FA}}{c_{FA} + c_{MISS}}$$

  Flag when $p > p^*$. The usual cutoff of 0.5 is right only when the two costs are equal.
- **Numeric features:** Replace the count ratio with the normal log density $-\frac{1}{2}\log(2\pi\sigma^2) - \frac{(x-\mu)^2}{2\sigma^2}$. Keep the $\log \sigma^2$ term, because it differs between labels. The variance floor protects against a feature that is constant within a label.

**Follow-ups:**

1. **Dependent features:** The model counts the same evidence several times. The probabilities move too close to 0 or 1, and then cost-based decisions suffer even when the top label is right. I would remove or merge duplicate features, then calibrate the scores on held-out data. If that is not enough, I would use a model that learns the interactions, and I would compare them on expected cost.
2. **Different base rates:** If only the class shares changed and $P(x \mid c)$ stayed the same, I replace the priors and keep the counts. Working from an old posterior, this means multiplying by $\pi^{new}_c / \pi^{old}_c$ and normalizing again. That shortcut fails if the old posterior was already rounded to 0, so the code goes back to the log likelihoods. If the features also drifted within a label, new priors do not fix it, and I would retrain on recent data.
3. **Limited reviews:** For each click, compute the gain from review, which is the smallest cost without review minus the expected cost with review. Sort by the gain and review the top $K$ with a positive gain. This is optimal when each review uses one slot and the clicks do not affect each other, because swapping in a click with a larger gain cannot raise the total cost. For a live stream, set a cutoff on the gain from recent days and adjust it as the budget is used.
4. **Checking the probabilities:** I would use a held-out set from a later time period. A reliability plot compares the predicted probability with the observed rate, and log loss or the Brier score gives one number. The final check is the realized cost of the decisions against simple baselines, such as always charging. Accuracy alone does not show whether a cost-based decision is good.
5. **Choice of model:** This model trains in one pass, updates easily, handles missing values and works with little data. Logistic regression learns the weights jointly, so correlated features hurt it less. Boosted trees learn interactions and often win on tabular data when there are enough labels. I would keep this one as a baseline and let held-out cost decide.
6. **Meaning of alpha:** It is a symmetric Dirichlet prior on the value probabilities of each label. The estimate is the posterior mean, so `alpha` acts like that many extra observations for each value. A small `alpha` trusts the data, and a large one pulls all values toward equal probability. I would choose it by held-out log loss.
7. **Uncertain costs or priors:** If the costs are uncertain but independent of the label given the row, use their expected values, because expected cost is linear in the costs. For uncertain priors, I would test a range and see where the action changes. If the action is the same over the whole range, the uncertainty does not matter for this row. If it changes, I would review the case or choose the action with the smallest worst-case cost.

**Pitfalls:**

- Multiplying 3,000 probabilities gives 0.0 for every label, and the division then fails. Sum the logs.
- Without smoothing, one value that a label never showed forces its probability to 0.
- Taking the most probable label and then looking up its cheapest action is wrong. In Example 2 it refuses in the protect scenario, and it can never choose review.
- A missing value is not a category unless the fact that it is missing carries information. If it does, add a separate "is missing" feature.
- A missing value must also leave the denominator, so use the count of present values and not the count of rows.
- A prior of 0 needs its own branch, because `math.log(0)` raises an error in Python.
- Exact float comparison makes ties depend on rounding. The tolerance of $10^{-9}$ assumes costs on an ordinary scale, so rescale the costs if they are tiny or huge.

**How to say it in the interview:**

1. "I will first agree on what a scenario is. I will take it as a cost table plus, if needed, new class shares."
2. "I will split the work into a model that gives probabilities and a rule that picks the action. Then a new scenario needs no retraining."
3. "The model stores counts for each label and feature. I assume independence within a label, and I will come back to when that breaks."
4. "I score in logs, add the log prior, subtract the maximum and normalize."
5. "For each action I take the expected cost under those probabilities, and I choose the smallest. With two labels, this becomes the threshold $c_{FA}/(c_{FA}+c_{MISS})$."
6. "I will test one row by hand, then an unseen value, a missing value and a tie. In production I would check calibration first, because the decisions use the probability itself."
