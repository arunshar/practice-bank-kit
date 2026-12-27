# b087: Bagging from scratch, solution

**Clarifying questions:**

1. Is the task classification with a hard majority vote? The report names base classifiers and a majority vote, so I assume yes. I would use a mean for a regression follow-up.
2. Does the template supply the base classifier, and does it predict one row or many at once? The report mentions a template but does not show it. I would read the template before I write any code.
3. How should a tie in the vote be broken? I return the smallest label, so the result does not depend on the order of the votes.
4. How big is each sample? I use the usual choice, $n$ rows drawn with replacement.
5. Do hidden tests fix a seed and a random library? If they do, the number and order of the random calls must match theirs, so I would ask for the exact calls.
6. Which imports does the template give me? The report says that I may not add others.

**Brute force:** The sampling and voting have little to improve, so the slow part is the tree. The direct method tries every feature and every threshold, and it counts the labels on both sides from the start each time. A node with $k$ rows has up to $d(k-1)$ thresholds, and each one costs $O(k)$. One node therefore costs $O(dk^2)$. The randomized tests use this method as the reference answer.

**Optimal approach:** Bagging has two short loops.

1. For each of the $B$ learners, draw $n$ row numbers with `randrange(n)`. Pick the rows and the labels with the same numbers, so that each label stays with its row.
2. Build a new learner and train it on that sample.
3. To predict, ask all learners and combine the answers.

The key insight for the tree is that neighboring thresholds differ by a few rows. Sort the rows by one feature. Then move the rows from the right side to the left side one at a time, and update the counts in $O(1)$ per row.

Let $c_k$ be the count of label $k$ on one side, and let $S = \sum_k c_k^2$. The weighted Gini impurity of a split of $m$ rows is

$$n_L\left(1 - \frac{S_L}{n_L^2}\right) + n_R\left(1 - \frac{S_R}{n_R^2}\right) = m - \left(\frac{S_L}{n_L} + \frac{S_R}{n_R}\right).$$

The best split therefore has the largest $S_L/n_L + S_R/n_R$. When a label with count $c$ gains one row, $S$ grows by $(c+1)^2 - c^2 = 2c + 1$. For class labels, the code compares two scores by cross multiplication of integers, so ties are exact and no rounding error can pick the wrong split.

This is the short version for an assessment that supplies the base learner:

```python
import random
from collections import Counter

def fit_bagging(rows, labels, n_estimators, make_learner, seed=0):
    rng = random.Random(seed)
    learners = []
    for _ in range(n_estimators):
        picked = [rng.randrange(len(rows)) for _ in range(len(rows))]
        learner = make_learner()
        learner.fit([rows[i] for i in picked], [labels[i] for i in picked])
        learners.append(learner)
    return learners

def predict_bagging(learners, row):
    counts = Counter(learner.predict_one(row) for learner in learners)
    most = max(counts.values())
    return min(label for label, count in counts.items() if count == most)
```

If the template predicts many rows at once, ask every classifier once for all rows. Then vote column by column with `zip(*answers)`. Variant 7 shows this form.

**Why it is optimal:** The argument treats the base learner as a black box.

- **Training:** The definition asks for $B$ samples of $n$ rows each, and each learner must receive its sample. That takes $\Omega(Bn)$ steps plus $B$ training runs. The two loops do this and nothing more.
- **Prediction:** Take an odd $B$ and two labels. An adversary can answer the first $B - 1$ questions with equally many votes for each label. The last learner then decides the result, so the worst case needs all $B$ answers. For a mean, any answer that was not read could change the result.

This does not prove that the tree is the fastest one possible. The code sorts again in every node. Sorting each feature once at the root and keeping that order while splitting removes the logarithm below the root. I would name this improvement and keep the shorter code.

**Complexity:** Let $D$ be the depth of the deepest tree. Hash map times are expected times. The number of distinct labels is treated as a constant for memory.

| Step | Time |
|---|---|
| Draw all samples | $O(Bn)$ |
| Train one tree | $O(D \cdot d\,n \log n)$, because each level holds at most $n$ rows |
| Train the ensemble | $O(B \cdot D \cdot d\,n \log n)$ |
| Predict one row | $O(d + BD)$ |
| Out-of-bag predictions | $O(Bn(1 + D))$ |

The trees and the stored row numbers take $O(Bn)$ memory, because a tree with at most $n$ leaves has at most $2n - 1$ nodes. The class also keeps the training rows for the out-of-bag estimate, which adds $O(nd)$. A tree on unlucky data can reach depth $n - 1$. The code builds and walks trees with loops, so such a tree does not hit Python's recursion limit of 1000.

**Variants:**

1. **Regression:** A leaf returns the mean, and the ensemble returns the mean of the leaves. The squared error of a side is $\sum y^2 - (\sum y)^2 / n$, and $\sum y^2$ is the same for every split of the node. The same formula $S_L/n_L + S_R/n_R$ works with $S = (\sum y)^2$. The code first subtracts one target of the node from all targets, which keeps the squares small. That shift must be the same for every feature. A different shift per feature makes the scores incomparable and picks wrong splits, and the tests cover this case. Integer targets stay exact. Float targets such as 0.1 give rounded scores, so two splits that tie on paper can come out in either order.
2. **Soft voting:** `predict_soft` averages the class shares in the leaves. It can disagree with the hard vote. Two learners with a share of 0.6 for label 1 and one learner with a share of 0 give a hard vote of 1, but the mean share is only 0.4. Fully grown trees usually have pure leaves, and then both votes agree.
3. **Out-of-bag estimate:** Store the row numbers of every sample. Row $i$ is predicted only by the learners whose sample does not contain $i$.
4. **Random forest:** Pick `max_features` random features again at every node. Picking them once per tree is a different method. The code sorts the picked features before the scan, so the split tie rule still holds.
5. **Sample size and pasting:** `max_samples` sets the size, and `replace=False` uses `rng.sample`. Pasting all $n$ rows with all features gives $B$ equal trees here, so it gains nothing.
6. **Supplied base learner:** `make_learner` returns a new object for each sample. Soft voting also needs the method `proba_one`.
7. **Complete the template:** `fit_template_ensemble` draws one sample per classifier and fits a new object on it. `predict_template_ensemble` calls each `predict` once, checks the length of every answer and votes per row. With $m$ query rows, the vote costs $O(Bm)$ expected time on top of the $B$ calls to `predict`. The interface is my assumption, so in the assessment I would follow the names in the template.

**Follow-ups:**

1. **Why bagging helps:** Suppose each learner has variance $\sigma^2$, and any two learners have correlation $\rho$. The variance of their mean is
   $$\rho\sigma^2 + \frac{1-\rho}{B}\sigma^2.$$
   The second term shrinks as $B$ grows. Each learner has the same expected prediction, so averaging gives the same bias as one learner trained on a bootstrap sample. The learners that gain most have low bias and high variance, such as deep trees. A linear model with many rows is already stable and gains little. This formula is for a mean. A majority vote has no such guarantee, and bagging a classifier that is usually wrong at some point can make it worse there.
2. **Share of rows in a sample:** A given row is missed by all $n$ draws with probability $(1 - 1/n)^n$, which tends to $e^{-1} \approx 0.368$. A sample therefore holds about 63.2% of the distinct rows, and about 36.8% are out of bag.
3. **Random forest and boosting:** A random forest is bagging of trees plus a random choice of features at each node. This choice lowers $\rho$, at the price of slightly weaker trees. Boosting trains its learners one after another, and each one works on the errors that are left. It mainly lowers bias, it often uses shallow trees, and it can overfit when it runs for too many rounds.
4. **Choosing $B$:** Increase $B$ until the out-of-bag error stops moving. More learners bring the ensemble closer to its limit for $B \to \infty$, so a larger $B$ does not add model capacity in the way that more boosting rounds do. The ensemble can still overfit if its limit does, for example with fully grown trees on noisy data. In that case I would limit the depth or raise the minimum leaf size. The costs of a large $B$ are time and memory.
5. **Out-of-bag error:** It needs no extra training, so it is a cheap check when $B$ is large. Each row is judged by only about 37% of the learners, so the estimate can be a little too high when $B$ is small. It misleads when rows are related, such as several rows of one user or neighboring points in time or space. A near copy of the row is then inside the sample. In that case I would draw whole groups, or use grouped or blocked cross-validation.
6. **Parallel training:** The learners do not depend on each other, so each one can run in its own process. I draw one seed per learner from a master generator before the work starts. The result then does not depend on which worker finishes first. In standard CPython, threads do not speed up this pure Python code because of the global interpreter lock, so I would use processes.
7. **Rare class:** Some samples may hold few or no rows of the rare class. I would draw the same number of rows from each class for every sample, which is called a balanced bootstrap. I would also use mean shares with a tuned cutoff and measure precision and recall. Balanced sampling changes the shares, so they need calibration before anyone reads them as probabilities.
8. **Streams and large data:** In a bootstrap sample, the number of copies of one row follows a binomial distribution with $n$ trials and probability $1/n$. For large $n$ this is close to a Poisson distribution with mean 1. For each arriving row and each learner, draw $k$ from Poisson(1) and give the row weight $k$. This needs no knowledge of $n$, but the base learner must accept updates. For stored data, each shard can train its own learners, as long as the rows were shuffled across shards.

9. **Vote with NumPy:** With the $B$ answers for one test row in `predictions`, the line is `np.argmax(np.bincount(predictions))`. `bincount` counts how often each integer from 0 up occurs. `argmax` returns the first largest count, so the smallest label wins a tie, which matches my tie rule. The line needs non-negative integer labels. A label of $-1$ raises `ValueError`, and string labels do not work. Float labels are unsafe too. NumPy 2.4.6 accepts `[0.0, 1.0]` with a deprecation warning, and other versions may reject it. Large labels allocate an array as long as the largest label. For general labels, I would map them to $0$ to $K-1$ with `np.unique(labels, return_inverse=True)` and map the winner back. This NumPy line is not part of `solution.py`, which uses only the standard library.
10. **Base Python only:** I count with `collections.Counter` and take `min` over the labels that have the largest count. If even that import is missing, a plain dictionary does the same job with `counts[label] = counts.get(label, 0) + 1`. The sampling needs a random source, so I would use the one that the template imports.

**Pitfalls:**

- Adding an import that the template does not give breaks a stated rule.
- `zip(*answers)` stops at the shortest answer, so a classifier that returns too few labels goes unnoticed without a length check.
- Sampling rows and labels separately breaks the pairs. Draw the row numbers once and use them for both.
- `random.randint(0, n)` includes `n` and reads past the end. Use `randrange(n)`.
- Reusing one learner object for all samples leaves $B$ references to the last model.
- Seeding the generator again inside the loop with the same seed gives $B$ equal samples.
- A list of counters indexed by the label breaks for labels such as `-1`, because Python reads a negative index from the end. The code counts with a dictionary.
- `Counter.most_common(1)` breaks a tie by the first label seen, so the answer would depend on the order of the learners.
- A sample can miss a class. Shares stored as plain arrays then have different lengths, so the code keys them by label.
- Two equal feature values cannot be separated, so a threshold between them must be skipped.
- Stopping at a split without gain makes the tree fail on XOR data, where the first split gains nothing but the second one solves the task.
- Scoring the training rows with all learners gives an error that is too low. Use the out-of-bag learners.

**How to say it in the interview:**

1. "Bagging trains $B$ learners on $B$ bootstrap samples and combines them with a vote or a mean. First I read the template, then I confirm the base classifier, the allowed imports and the tie rule."
2. "I start with sampling and voting, because they are the core. I draw row numbers once per learner, so each label stays with its row, and I use a seeded generator."
3. "If the template supplies the classifier, I call it and skip this step. Otherwise I write a stump first. I sort by one feature and move rows from right to left, so each threshold costs constant time. The tree applies the same step to each side."
4. "I check it with fixed samples on four rows. One sample has only class 0, so its learner votes 0 everywhere, and the other two still win at $x = 4$."
5. "Training takes $B$ tree fits, and a prediction takes $B$ walks down a tree. Training is easy to run in parallel."
6. "Averaging lowers the variance and keeps the bias of a single bootstrapped learner. The gain is limited by the correlation between learners, and a random forest lowers that correlation by picking random features at each node."
