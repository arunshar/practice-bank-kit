# j050: Neural network with two labels on tabular data (solution)

The source gives only a short summary, so this answer solves the rebuilt problem in `question.md`. The real round likely allows PyTorch. The end of this file has that version, and the standard-library code shows what PyTorch does for you.

**Clarifying questions:**
- What are the two labels, and is each one yes/no, multi-class or numeric? I assume two yes/no labels, and Variant 3 covers several classes.
- Can a row have one label and lack the other? This decides whether I need a mask in the loss.
- When does each label become known? A dispute can arrive weeks after the payment, so a recent "no" may only mean "not yet".
- Which columns exist at prediction time? A column that is filled in after the outcome leaks the answer.
- What does each kind of mistake cost? The answer picks the metric and the threshold.
- May I use PyTorch, pandas and scikit-learn, and will the code be run?

**Brute force:** Build the network and its loss first. Then nudge each parameter up and down by a small step, and measure how the loss changes. Let $n$ be the number of rows, $d$ the number of features, $h$ the hidden size and $C$ the total number of output units. The network has $P = hd + h + Ch + C$ parameters. One loss costs $O(nP)$, so this gradient costs $O(nP^2)$. It is too slow for training, but it is easy to trust. The tests use it to check the fast gradient.

**Optimal approach:** The chain rule gives every derivative in one backward pass, because all parameters share the same intermediate values.

1. *Clean the table.* Learn the median, the mean, the spread and the category list from the training rows only. A missing number gets the median plus a flag, because the fact that a cell is empty can carry signal. One extra category position takes missing and unseen values.
2. *Split by label pair.* Group the rows by both labels together, shuffle each group and cut each group at the same fraction. Splitting on one label alone could leave the validation set without any row where the other label is positive.
3. *Run forward.* For a row $x$, compute $a = \max(0, Wx + b)$ and then one logit $z_j = v_j \cdot a + c_j$ per label. The logit is the output before the sigmoid.
4. *Compute the loss from the logit.* The loss of a positive row is $\log(1 + e^{-z})$, and the loss of a negative row is $\log(1 + e^{z})$. The form $\max(z, 0) + \log(1 + e^{-|z|})$ avoids overflow.
5. *Run backward.* The slope at each logit is $\delta_j = \sigma(z_j) - y_j$. The gradient of $v_j$ is $\delta_j a$, and the gradient of $c_j$ is $\delta_j$.
6. *Add the two signals at the shared layer.* Hidden unit $k$ receives $s_k = \sum_j \delta_j v_{jk}$. When $a_k > 0$, the gradient of row $k$ of $W$ is $s_k x$. This sum is the main idea of the question. Both labels teach the same hidden layer through it.
7. *Update with Adam in shuffled batches.* Record the loss on all rows after each epoch, so that a broken run is visible early.
8. *Evaluate each label separately.* Use average precision on the validation rows and compare it with the base rate. A random ranking has an expected average precision close to the share of positives.

**Worked check:** In Example 2 the hidden values are $(\ln 3, 0)$, so the logits are $\ln 3$ and $0$. The probabilities are $0.75$ and $0.5$. The slopes are $\delta_1 = 0.75 - 1 = -0.25$ and $\delta_2 = 0.5$. Unit 1 feeds only output 1, so its signal is $-0.25$ and its weight gradient is $-0.25 \cdot (\ln 3, -5) = (-0.2747, 1.25)$. Unit 2 is inactive, so its weight gradient is zero.

**Why it is optimal:** The claim here is only about the cost of the gradient. The backward pass does a constant number of extra multiplications for each multiplication in the forward pass, so the gradient costs the same order as the loss itself. Any exact method must also read all $nd$ inputs, because with one active hidden unit and nonzero weights, a change in any one entry changes the loss. It must write $P$ numbers as well. That proves a lower bound of $\Omega(nd + P)$. Our $O(nP)$ is above this bound, and I do not claim that the gap cannot be closed. Nothing here shows that this network is the most accurate model for the table.

**Complexity:**

| step | time | extra space |
|---|---|---|
| Encoder | $O(n \log n)$ per column, plus the size of the output | the output |
| Split | $O(n \log n)$ | $O(n)$ |
| `loss`, `gradient`, one epoch of `fit` | $O(nP)$, plus $O(P)$ per batch for the update | $O(P)$ |
| `predict` | $O(nP)$ | $O(n)$ results |
| `average_precision` | $O(n \log n)$ | $O(n)$ |

**Variants:**

1. *Missing labels.* Skip the unknown label in the loss and in the backward pass. Divide each label's sum by its own count of known rows. Filling an unknown label with 0 would teach the network that the event did not happen. A small batch can hold very few known rows for one label, and its average is then noisy. Larger batches help.
2. *Rare positives and unequal labels.* The positive weight $w$ multiplies the loss of positive rows, so the slope of a positive row becomes $-w\,\sigma(-z)$. The loss weight multiplies everything for that label. A positive weight also shifts the output. In the ideal case it multiplies the odds by $w$. An output $q$ then maps back to the probability $p = q / (q + w(1 - q))$.
3. *A label with several classes.* The output becomes $k$ logits with a softmax. The loss is $-\log p_y$, and the slope is $p - e_y$, where $e_y$ is 1 at the true class and 0 elsewhere. The shared layer still adds up all incoming signals, so the rest of the code does not change.

**Follow-ups:**

1. *Which parts of the data would you look at first?* I would spend the first five to eight minutes here, and I would say what each finding changes.

| check | what it changes |
|---|---|
| Column types, and numbers stored as text | parsing rules |
| Share of missing cells, per label value | whether the missing flag carries signal |
| Repeated rows, and many rows per merchant | split by merchant, so one merchant is not on both sides |
| Skewed amounts | a signed log before scaling |
| Number of distinct values per category | one-hot columns or an embedding |
| Base rate of each label | metric, positive weight and threshold |
| Counts of the four label pairs | whether a shared network is likely to help |
| Time range and label delay | split by time, and drop rows whose label is not final |
| One column that predicts a label almost perfectly | a likely leak, so ask when that column is written |

2. *Why one network?* Two related labels can share useful hidden features. The label with more positives then helps the rarer one. One model is also cheaper to serve. I would use two models when the labels need different features, when they are retrained on different schedules, or when validation shows that one label gets worse. I would train both options and compare each label.
3. *How do you choose the loss weights?* I start at 1 and 1, and I look at the size of each loss and of its gradient on the shared layer. Then I try a few ratios and compare the per-label validation metrics. The total loss cannot be compared across different weights, because the weights change its scale. The business cost decides which label may lose a little.
4. *How do you know the gradient is right?* I compare it with finite differences on a tiny random network. I also check that the network can overfit four rows, because a model that cannot do that usually has a bug. The tests here do both. A ReLU kink very near zero can cause a false alarm in the first check, so I use random inputs and a small step.
5. *What changes at 1% fraud?* Accuracy becomes useless, because a constant "no" scores 99%. I report average precision, and recall at a fixed review budget. I use larger batches or a positive weight, and I keep the validation set at its natural rate. I choose the threshold from costs. With calibrated probabilities, blocking pays when $p\,c_{miss} > (1 - p)\,c_{block}$, so the threshold is $c_{block} / (c_{block} + c_{miss})$.
6. *Would you use a neural network at all?* I would first train logistic regression and gradient-boosted trees. Boosted trees are often a strong choice on small and medium tables, and they need less scaling work. A network is attractive when there are many rows, several labels, large categorical columns, or text and sequence inputs. If the trees win on validation, I would say so and ship them.
7. *How do you limit overfitting?* I keep the hidden layer small and stop when the validation metric stops improving. Weight decay and dropout come next. I select settings on validation data and touch a separate test set once.
8. *What about 50,000 values in one column?* One-hot columns would add 50,000 weights for each hidden unit, and most values would be rare. I would group rare values and learn an embedding, which is a short trained vector per value. Hashing is a simpler fallback. An encoding built from label averages must be computed out of fold, because otherwise each row sees its own label.
9. *What would you check before launch?* I would check that offline and online features match on the same payment. I would run the model in shadow mode, and then review calibration, latency and the error rates per country and merchant size. After launch I would track feature drift and score drift. Blocked payments have no observed outcome, so a small random share must pass to keep the labels honest.

**Pitfalls:**
- Fitting the median or the scaler on all rows leaks validation data into training.
- Overwriting the signal from label 1 with the signal from label 2 at the shared layer is a common bug. The two signals must be added.
- Starting all weights at the same value keeps all hidden units identical, so the layer behaves like one unit.
- Computing $\log(\sigma(z))$ directly fails at $z = -1000$, because the sigmoid rounds to 0.
- `50 * 0.29` is slightly below 14.5 in floating point, so a plain half-up rounding of a split count gives 14. The code uses an exact fraction.
- A softmax across the two labels is wrong. The labels are not exclusive, so each one needs its own sigmoid.
- A constant column has zero spread, and dividing by it fails. Rounding can also leave a tiny false spread, so the code compares the smallest and the largest value.
- Label $-1$ is a common code for "unknown", and it would silently select the last class. The code raises `ValueError`.
- The text `NA` can be a real country code. The code treats it as missing only in numeric columns.
- Tied scores must enter average precision together, because otherwise the result depends on the row order.

**How to say it in the interview:**
1. "I will confirm the label types, whether labels can be missing, and which columns exist at prediction time."
2. "I will spend a few minutes on the data: types, missing cells, base rates, the four label pairs and possible leaks. Each finding will map to one step in the code."
3. "I will split first and fit the encoder on the training rows only."
4. "The model has one shared layer and one output per label. The loss is a weighted sum of two sigmoid cross-entropies, computed from logits."
5. "Before real training, I will overfit a tiny batch. If that fails, I look for a bug before I tune anything."
6. "I report average precision per label against the base rate and a simple baseline. Then I say what I would try next and what could go wrong in production."

**PyTorch version:** I did not run this code, because PyTorch is not installed here. It assumes that the encoder above made the features, and it uses NaN for an unknown label.

```python
import torch
from torch import nn

class TwoHeadNet(nn.Module):
    def __init__(self, n_features: int, hidden: int = 64, dropout: float = 0.1):
        super().__init__()
        self.shared = nn.Sequential(
            nn.Linear(n_features, hidden), nn.ReLU(), nn.Dropout(dropout)
        )
        self.heads = nn.Linear(hidden, 2)  # one logit per label

    def forward(self, x):
        return self.heads(self.shared(x))  # logits, no sigmoid here

def masked_loss(logits, y, loss_weights, positive_weights):
    known = ~torch.isnan(y)
    target = torch.where(known, y, torch.zeros_like(y))
    each = nn.functional.binary_cross_entropy_with_logits(
        logits, target, pos_weight=positive_weights, reduction="none"
    )
    per_label = (each * known).sum(0) / known.sum(0).clamp(min=1)
    return (loss_weights * per_label).sum()

def train(model, loader, x_valid, y_valid, loss_weights, positive_weights, epochs=20):
    optimizer = torch.optim.AdamW(model.parameters(), lr=1e-3, weight_decay=1e-4)
    for epoch in range(epochs):
        model.train()
        for x, y in loader:
            optimizer.zero_grad()
            masked_loss(model(x), y, loss_weights, positive_weights).backward()
            optimizer.step()
        model.eval()  # turns dropout off for validation
        with torch.no_grad():
            valid = masked_loss(model(x_valid), y_valid, loss_weights, positive_weights)
        print(epoch, valid.item())
```

Three details matter here. The model returns logits, because the loss function applies the sigmoid itself. The labels must be floats of shape `(batch, 2)`. The unknown labels are replaced before the loss, because NaN times zero is still NaN.
