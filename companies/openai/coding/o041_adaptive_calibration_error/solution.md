# o041: solution

**Clarifying questions:**

- Is the loss the cross-entropy with the natural log? I assume yes, with no label smoothing.
- How does a tie for the largest probability count? It decides whether two of the bounds are reached or only approached.
- Does ACE score every class or only the predicted class? The standard form scores every class, and I offer the other as a variant.
- What happens when $N$ is not divisible by the number of bins, or when there are more bins than examples?
- Is the curve plotted against training step or against the number of bins?

**Brute force:** For each class and each example, count how many examples rank before it. The rank gives the bin directly. This costs $O(K N^2)$ time. The test file uses this version with exact fractions as its reference.

**Optimal approach:**

Part 1 needs only one fact about ten numbers that add up to 1.

| Prediction | Range of $p_y$ | Lower bound of loss | Upper bound of loss |
|---|---|---|---|
| Correct | $1/10 \le p_y \le 1$ | $0$ | $\ln 10 \approx 2.303$ |
| Wrong | $0 \le p_y \le 1/2$ | $\ln 2 \approx 0.693$ | $\infty$ |

- **Correct:** The true class holds the largest probability. The largest of ten numbers is at least their mean, which is $1/10$. The loss is therefore at most $\ln 10$.
- **Wrong:** Some other class $j$ has $p_j \ge p_y$. Since $p_j + p_y \le 1$, we get $p_y \le 1/2$. The loss is therefore at least $\ln 2$. Nothing keeps $p_y$ away from 0, so there is no finite upper bound.
- **Are the bounds reached?** A finite softmax never outputs exactly 0 or 1 in exact arithmetic, so 0 and $\infty$ are only approached. The values $\ln 10$ and $\ln 2$ need a tie. They are reached when the tie rule gives the needed outcome, and otherwise they are only approached.
- **Clipping:** If the code clips probabilities at $\epsilon$, the wrong case has the finite upper bound $-\ln \epsilon$. For $\epsilon = 10^{-7}$ this is about 16.1.

Part 2 sorts each class column once. The key insight is that a bin is a run of neighbors in sorted order, so running sums give its confidence and its hit rate with two subtractions. The bin edges are $\lfloor rN/R \rfloor$, which makes the sizes differ by at most one. Once the running sums exist, any other bin count costs only $O(R)$ per class.

**Why it is optimal:** Any method must read all $NK$ probabilities, because changing one of them can change the answer. That gives a lower bound of $\Omega(NK)$. The sort adds a factor of $\log N$. A full sort is not strictly needed, because repeated selection of the bin edges takes $O(K N \log R)$ expected time. I keep the sort because it is short, it is fast for 10,000 images, and it serves every bin count at once.

**Complexity:** ACE takes $O(K N \log N)$ time for the sorts and $O(KR)$ for the bins, with $R$ cut to at most $N$. This code keeps a checked copy of the input and the running sums, so it uses $O(KN)$ extra space. Handling one class at a time would lower the working space to $O(N)$.

**Variants:**

- **Thresholded ACE:** With ten classes, most probabilities are close to 0. Their gaps are tiny and they pull ACE down. A threshold removes them. The bins must be built after the filter.
- **Top-label ACE:** Use the largest probability of each row as the confidence and "prediction was correct" as the hit. This costs $O(NK + N \log N)$.
- **ECE:** Bins have equal width, and each gap is weighted by its share of the examples. An empty bin adds 0. The time is $O(NK + R)$.
- **ACE against bin count:** Sort once and read each bin count from the running sums. The time is $O(KN \log N + K \sum R)$.
- **Overlapping bins:** Slide a window of fixed size over the sorted order and average all $N - w + 1$ gaps. The running sums make this $O(N)$ per class after the sort.

A NumPy version of the base metric is short. I ran it against `solution.py` on random input, and the results agreed.

```python
import numpy as np

def ace_numpy(probs, labels, num_bins=15):
    probs, labels = np.asarray(probs, float), np.asarray(labels)
    n, k = probs.shape
    order = np.argsort(probs, axis=0, kind="stable")
    hits = labels[:, None] == np.arange(k)
    diff = np.take_along_axis(hits - probs, order, axis=0)
    r = min(num_bins, n)
    edges = np.arange(r + 1) * n // r
    sums = np.add.reduceat(diff, edges[:-1], axis=0)
    return float(np.abs(sums / np.diff(edges)[:, None]).mean())
```

**Follow-ups:**

1. **Why the curve is jagged, and how to smooth it:** ACE is an average of absolute values of noisy numbers, and it uses hard bin edges.
   - **Few examples per bin:** The hit rate is a mean of $m$ zeros and ones, so its standard error is about $\sqrt{p(1-p)/m}$. More bins mean a smaller $m$ and more noise. With 10 classes, only about one tenth of the examples are positive for each class, so the noisy part of the order is short.
   - **Hard edges:** A small change in the model reorders the examples. One example then crosses an edge, and two gaps jump at once. Changing the bin count moves every edge, so ACE against bin count jumps as well.
   - **Absolute value:** Noise in both directions raises the gap, so noise does not cancel between bins.
   - **Smoothing through the binning:** Use fewer bins, or require a minimum count per bin. Average ACE over several bin counts, or use overlapping windows. A kernel estimate of the hit rate also removes the hard edges.
   - **Smoothing in other ways:** Use more evaluation examples, keep the evaluation set fixed, and average over neighboring checkpoints. Plot a bootstrap band, so that readers can see which jumps are noise.
   - **The cost:** Wide bins hide real errors, because a positive gap and a negative gap cancel inside one bin. In the first example, ACE is 0.025 with 1 bin and 0.325 with 2 bins. Smoothing over checkpoints also delays a real change.

   I checked this on synthetic data with 10 classes and 40 simulated checkpoints, averaged over 5 seeds. Each logit vector is $aT(a\,e_y + z)$, where $e_y$ is the one-hot label and $z$ is standard normal noise. The signal $a$ grows from 1 to 3, and the overconfidence factor $T$ grows from 1 to 1.5. The noise of neighboring checkpoints has correlation 0.95. Roughness is the mean absolute second difference of the curve, in units of 0.0001.

   | Method | 500 examples | 2,000 examples |
   |---|---|---|
   | 15 bins | 24.6 | 12.4 |
   | 50 bins | 29.3 | 14.2 |
   | 5 bins | 19.1 | 10.7 |
   | Mean over 10 to 20 bins | 18.3 | 8.8 |
   | Overlapping windows of $N/15$ | 20.2 | 10.2 |
   | Moving average over checkpoints, weight 0.3 | 5.1 | 2.6 |

   Four times the data cut the roughness in half, and averaging over checkpoints helped most. Compared with 15 plain bins, the better binning methods and the smaller bin count lowered it by about 14% to 29%. These figures describe one simulation and not MNIST.

2. **What one loss value tells you:** For ten classes, a loss below $\ln 2$ means that the prediction is correct. A loss above $\ln 10$ means that it is wrong. Between the two, both outcomes are possible. The bound also works on averages. Every wrong example costs at least $\ln 2$, so the error rate is at most the mean loss divided by $\ln 2$.

3. **ACE against ECE:** A trained MNIST model puts most top confidences near 1. Bins of equal width are then nearly empty except for the last one, so ECE rests on very few bins. ACE gives every bin the same number of examples. ACE also scores all classes, while ECE looks only at the predicted class. ACE has two weaknesses. Tiny probabilities dominate when there are many classes, and a bin can cover a wide range of confidence where data is sparse.

4. **ACE of a perfect model:** It is above 0 on a finite sample. If all $m$ examples in a bin have probability $p$, the expected gap is about $\sqrt{2p(1-p)/(\pi m)}$ for large $m$. I used the same synthetic setup with $a = 3$ and $T = 1$, where the softmax output is the exact posterior. The accuracy is about 90%. The table shows ACE averaged over 20 draws.

   | Examples | 5 bins | 15 bins | 50 bins | 150 bins |
   |---|---|---|---|---|
   | 500 | 0.006 | 0.008 | 0.013 | 0.019 |
   | 2,000 | 0.003 | 0.004 | 0.007 | 0.011 |
   | 8,000 | 0.001 | 0.002 | 0.004 | 0.006 |

   Four times the data cuts this floor roughly in half. The floor also depends on the model, because probabilities near 0 or 1 add little noise. Compare two models only with the same $N$ and the same bin count, and report the floor next to the score.

5. **Flat accuracy with rising loss:** The usual cause is overconfidence. The same images stay wrong, but their loss has no upper bound and keeps growing as the model becomes surer. A correct example can improve only down to 0. I would confirm this with a reliability plot. Then I would fit one temperature on a validation set by minimizing the cross-entropy. A positive temperature divides all logits by the same number, so the predicted class and the accuracy do not change. Early stopping and label smoothing are options during training.

6. **Distributed data:** Exact equal-count bins need global quantiles for each class. A practical method builds a quantile sketch per class on each worker and merges the sketches into shared edges. A second pass sums the count, the confidence and the hits per bin, and these sums add across workers. The edges are approximate, so the bin sizes are only nearly equal.

**Pitfalls:**

- Equal probabilities have no natural order. With four rows of `[0.5, 0.5]` and 2 bins, the labels 0, 0, 1, 1 give ACE 0.5, and the labels 0, 1, 0, 1 give 0. Saturated float32 output makes many ties. A file sorted by label is the dangerous case, so shuffle it with a fixed seed first, or replace each tied hit by the mean hit rate of its group.
- `float("0.5")` succeeds in Python, even with non-ASCII digits. The code rejects text, so a column read as strings cannot pass unnoticed.
- A label of $-1$ reads the last class in Python without an error. The code checks the range.
- More bins than examples creates empty bins and a division by zero.
- Taking the absolute value per example instead of per bin measures a different thing.
- The ACE mean gives each bin equal weight. The ECE mean weights by count.
- `np.array_split` also gives nearly equal bins, but it puts the larger ones first. Its result can differ slightly from the rule used here.
- A low ACE does not mean a good model. Predicting $1/10$ for every image of a balanced set gives ACE 0 with one bin, and the accuracy is chance.

**How to say it in the interview:**

1. "I will start with the bounds. A correct class has at least one tenth of the mass, so the loss lies between 0 and $\ln 10$. A wrong one has at most half, so the loss is at least $\ln 2$ with no upper limit."
2. "ACE sorts each class column, cuts it into bins of equal count, and averages the gap between hit rate and confidence. Let me confirm the tie rule and what to do with leftover examples."
3. "I sort once per class and keep running sums, so each bin costs two subtractions. The total is $K N \log N$."
4. "My tests cover a hand-computed case, a perfect model, a fully wrong model, uneven bins, more bins than examples, ties, bad labels and a brute-force comparison."
5. "The curve is jagged because each bin holds few examples, the edges are hard, and the absolute value keeps the noise. I would use more data, average over bin counts or overlapping windows, and show a bootstrap band."
6. "Even a perfectly calibrated model scores above 0, so I would report that noise floor and compare models at the same sample size."
