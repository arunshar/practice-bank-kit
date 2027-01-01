# i030: Solution

**Clarifying questions:**

- Is NumPy allowed for this problem? The rule differs between sittings, so I read it first.
- What do `fit` and `predict` of the provided tree accept and return? Does it predict one row or many rows?
- Which label wins a tie?
- Where does the seed go, and does a hidden test expect one exact random stream?
- Is each resample as large as the training set?

**Brute force:** For each row, loop over every distinct label and call `votes.count(label)`. With $T$ trees, $N$ query rows and $K$ distinct labels among the votes of a row, this costs $O(NTK)$ time. It is correct, and the tests use it as the reference.

**Optimal approach:** The task has two small steps, and each one has a single idea.

1. *Resampling draws positions.* `rng.choices(range(n), k=n)` gives $n$ independent positions with replacement. The same position list then indexes both the rows and the labels, so every row keeps its label.
2. *Voting turns the table on its side.* The predictions arrive as one list per tree, but a vote needs one list per row. `zip(*tree_predictions)` gives that view. A `Counter` counts each row's votes in one pass, and the smallest label among the top counts wins.

`fit` repeats step 1 for each tree and trains a new tree on each resample. `predict` asks every tree and runs step 2.

**Why it is optimal:** A resample has $n$ entries, so writing it out takes $\Omega(n)$ time. For voting, consider one row and two labels, 0 and 1. Suppose an algorithm leaves one of the $T$ votes unread. An adversary can answer the other $T-1$ votes so that the unread vote decides the result:

- If $T$ is odd, the adversary gives $(T-1)/2$ votes to each label. The last vote picks the winner.
- If $T$ is even, it gives $T/2$ votes to label 1 and $T/2-1$ votes to label 0. A last vote of 1 makes 1 the winner, and a last vote of 0 makes a tie, so 0 wins.

An exact deterministic algorithm must therefore read all $T$ votes in the worst case. The rows are independent, so the total is $\Omega(NT)$, and the counting pass matches it. This argument covers the two steps you write. It says nothing about the cost of training the trees.

**Complexity:** Let $n$ be the training rows, $d$ the features, $T$ the trees, $N$ the query rows and $D$ the depth of a tree.

| Step | Time | Extra space |
|---|---|---|
| One resample | $O(n)$ | $O(n)$ |
| Merging the votes | $O(NT)$ expected, because of hashing | $O(NT)$ for the table |
| Training one tree here | $O(D\,d\,n \log n)$ | $O(n)$ |
| Bagged training | $O(T\,D\,d\,n \log n)$ | $O(Tn)$ for the trees and the out-of-bag sets |
| Prediction | $O(NT(D + d))$ plus the vote, because each tree here also checks all $d$ features of each row | $O(NT)$ |

The depth $D$ is near $\log n$ for balanced trees, but it can grow in proportion to $n$. One test builds a tree deeper than 1,000 levels, so `fit` uses an explicit stack.

**Variants:**

1. **The tree is your job too:** For each feature, sort the rows of the node and move them from right to left one at a time. A class count that grows from $c$ to $c+1$ changes the sum of squares by $2c+1$, so each step takes constant time. The lowest weighted Gini impurity is the same as the highest score
   $$S = \frac{\sum_k L_k^2}{n_L} + \frac{\sum_k R_k^2}{n_R},$$
   where $L_k$ and $R_k$ are the class counts on the two sides. The code compares scores as integer fractions, so rounding cannot break a tie the wrong way. It allows a split with zero gain, because the exclusive-or pattern needs one before the next level can separate the labels. The method is greedy. It picks the best split at each node, and it does not promise the smallest tree.
2. **NumPy is allowed:** Use one index array for both inputs. `np.unique` maps any labels, including negative ones, to codes that start at 0. `argmax` returns the first maximum, so the smallest label wins a tie.

   ```python
   import numpy as np

   def bootstrap_sample_np(x, y, rng):            # rng = np.random.default_rng(seed)
       positions = rng.integers(0, len(x), size=len(x))
       return x[positions], y[positions]

   def aggregate_predictions_np(table):           # shape (trees, rows)
       table = np.asarray(table)
       names, codes = np.unique(table, return_inverse=True)
       codes = codes.reshape(table.shape)
       counts = np.stack([(codes == k).sum(axis=0) for k in range(len(names))])
       return names[counts.argmax(axis=0)]
   ```

   I ran the voting function against `aggregate_predictions` on random tables, and the answers matched. The unit tests do not include it, because they use only the standard library.
3. **Trees that predict numbers:** Take the mean per row. `math.fsum` keeps the rounding error small. A median is an option when a few trees give extreme values.

**Follow-ups:**

1. **Why does bagging reduce overfitting?** A deep tree has low bias and high variance, so a small change in the data can change the whole tree. Suppose each of $T$ trees has prediction variance $\sigma^2$ and each pair has correlation $\rho$. The variance of their mean is
   $$\rho\sigma^2 + \frac{1-\rho}{T}\sigma^2.$$
   More trees shrink the second term. The first term stays, so the gain is limited by how alike the trees are. The formula is exact for averages, and it is a guide for votes. Bias stays about the same, so bagging helps little when the base model underfits.
2. **What are the advantages and disadvantages of ensembles?** They are usually more accurate and more stable than one deep tree, and the trees train in parallel. They cost about $T$ times as much to train, store and run. They also lose the readable list of rules that a single tree gives. Feature importance or permutation tests give back only part of that view.
3. **How do Gini impurity and information gain differ?** Gini impurity is $1-\sum_k p_k^2$. It is the chance that two independent draws from the node have different labels. Information gain is the drop in entropy $-\sum_k p_k \log_2 p_k$ after the split. Both are zero for a pure node and largest for an even mix. They often choose similar splits, and Gini avoids the logarithm.
4. **How can you estimate the test accuracy without a validation set?** One draw misses a given row with chance $1-1/n$, so a whole resample misses it with chance $(1-1/n)^n$, which approaches $e^{-1} \approx 0.368$. About 37% of the trees never saw the row, and only those trees vote on it. The share of correct votes is the out-of-bag accuracy. With few trees some rows have no voter, so the code returns `None` for them. Rows that are near copies of each other, or that share a user, still leak information, and then I would resample whole groups.
5. **How does a random forest differ from bagged trees?** A random forest also draws a random subset of features at every split. Strong features then stop dominating every tree, so $\rho$ falls. Each tree gets a little weaker in exchange. A common starting point for classification is about $\sqrt{d}$ features. The draw happens at each split, and drawing once per tree is a different method.
6. **How does bagging differ from boosting?** Bagging trains independent trees and mainly lowers variance, so it uses deep trees. Boosting trains trees in order, and each new tree corrects the errors so far. It mainly lowers bias, so it uses shallow trees. More trees in bagging do not usually cause overfitting, but too many boosting rounds can.
7. **How would you train in parallel and keep the same model?** Give each tree its own generator, seeded from the main seed and the tree number. The result then does not depend on which worker finishes first. The code here draws all resamples from one stream in order, so a parallel version would draw the positions first or switch to one generator per tree. In Python I would use processes, because standard builds hold a global lock during Python bytecode.
8. **What would you change when one class is very rare?** A resample can miss a rare class entirely. I would draw within each class, or draw a balanced sample for each tree. I would also set the decision threshold from vote shares on validation data, and report precision and recall in place of plain accuracy. A balanced sample shifts the vote shares, so they need calibration before anyone reads them as probabilities.

**Pitfalls:**

- Calling `choices` once for the rows and once for the labels destroys the pairs. Draw positions once, or draw zipped pairs.
- `random.sample` draws without replacement. With `k=n` it only shuffles the data, and every tree sees the same rows.
- Creating the generator inside the loop with the same seed gives every tree the same resample.
- Fitting one shared tree object again and again leaves $T$ references to the last model.
- `Counter.most_common(1)` breaks ties by first appearance, so the answer depends on the order of the trees. State a tie rule and code it.
- `zip` stops at the shortest list, so a tree with a missing prediction would silently drop rows. The code checks the lengths.
- `numpy.bincount` rejects negative labels, and a list indexed by label would silently count label $-1$ in the last slot. A dictionary avoids both problems.
- In a timed assessment, get a working version first. The checks and the extra methods here are for study.

**A small run:** `python3 solution.py` trains on 300 rows with 15% flipped labels and tests on 2,000 clean rows, all from one fixed seed. One full tree scored 0.821 on the test rows, 50 bagged trees scored 0.894, and a random forest of 50 trees scored 0.906. This is one synthetic data set, so it illustrates the idea and proves nothing general.

**How to say it in the interview:**

1. "I will check the NumPy rule and the tree's interface first. I will assume that `predict` returns one label per row and that the smallest label wins a tie."
2. "Bagging needs two steps from me. I resample the rows with replacement for each tree, and then I merge the predictions by a vote."
3. "For the resample I draw one list of positions and use it for both rows and labels, so the pairs stay together."
4. "The predictions come as one list per tree. I transpose them, count each row's votes, and take the top label with the tie rule."
5. "Resampling is linear in the rows, and voting reads each prediction once, so it is trees times query rows."
6. "I test one row, a tie, and a check that every sampled row still has its label. If time allows, I add the out-of-bag accuracy, because about 37% of the trees never saw a given row."
