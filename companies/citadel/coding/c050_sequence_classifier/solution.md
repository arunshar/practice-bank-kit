# c050: Solution

**Clarifying questions:**

- What is a point? It could be a time step, a row in a set or a location. The answer decides whether order carries information.
- If I shuffle the points, should the label stay the same? This is the most important question, because a later part changes the order.
- Does the number of points carry information once lengths differ?
- Why would a feature be missing? It could be missing at random, or the gap itself could be a signal.
- Is there a data set? If not, I will make labeled toy data to show that training works.
- Which mistake costs more, a false 1 or a false 0? This sets the decision threshold.

**Brute force:** Flatten the $16 \times 6$ values into one vector of 96 numbers and fit logistic regression. One training pass over $S$ sequences costs $O(96 S)$. This is a good first result because it runs within minutes. It has three limits. It accepts only one length, it ties each weight to a position, and its decision boundary is linear. The class `FixedLengthClassifier(linear=True)` is this baseline. The default version adds hidden layers, so it can learn interactions, but it keeps the first two limits.

A nearest-neighbor rule needs no training. Its prediction cost grows with the size of the training set, and it still needs a distance between sequences of different lengths.

**Optimal approach:** Use one small network for every point, average its outputs, and classify the average. The same model then handles any length and any order.

1. Scale each feature with the training mean and standard deviation. Fill missing values and add a flag for each feature.
2. Apply the same encoder $\phi$ to every point. Its weights do not depend on the position or on the length.
3. Average over the real points: $z = \frac{1}{n} \sum_{i=1}^{n} \phi(x_i)$. The size of $z$ does not depend on $n$.
4. Add the length to $z$ if it carries information. Then a small head $\rho$ gives one raw score $s = \rho(z)$.
5. Train with binary cross-entropy on the raw score, and apply the sigmoid only at prediction time.

The key insight is that a sum does not care about the order of its terms, and dividing by $n$ keeps the scale steady across lengths. The head after the average also matters. Without a nonlinear head, the score is only an average of per-point scores, and it could not detect, for example, that the average itself is far from zero in either direction.

The loss for a raw score $s$ and a label $y$ is

$$\max(s, 0) - s y + \log(1 + e^{-|s|}).$$

It equals the textbook formula, and it never takes the logarithm of 0. Its derivative with respect to $s$ is $\sigma(s) - y$, which makes the hand-written training step short.

**Why it is optimal:** No single model is best for every data set, and the source gives no data. What I can defend is that this design fits the stated requirements.

- **Order:** Reordering the points reorders the terms of the sum, so $z$ and the score stay the same, apart from rounding error. The model does not have to learn this from shuffled examples.
- **Length:** Every length gives a $z$ of the same size, so no resampling is needed.
- **Cost:** Prediction takes time linear in the number of values. Some rules need every value. One such rule returns 1 when any value is positive. If all values read so far are negative, an unread value could still change the answer. So a model that covers such rules needs $\Omega(nd)$ time in the worst case, and this one is linear in $n$ and $d$ for a fixed width.

**Complexity:** Let $H$ be the hidden width, $d$ the number of features, $P$ the number of training points, $S$ the number of training sequences and $E$ the number of epochs.

- Training takes $O(E (P d H + S H^2))$ time.
- Prediction takes $O(n d H + H^2)$ time for one sequence of $n$ points.
- The model stores $O(d H + H^2)$ numbers. With $d = 6$ and $H = 8$, the default variable-length model has 185 weights. The flattened network has 857, and the flattened linear model has 97.
- A self-attention layer would compare all pairs of points, which takes $O(n^2)$ time per sequence. With at most 100 points this is affordable, so the reason to skip it is the short session.

**Variants:**

- **Order-free sets of different sizes:** Only a title was available. The default `VariableLengthClassifier` is a direct answer to it.

**Follow-ups:**

1. **Different lengths:** The shared encoder and the average handle 16 to 100 points inside the model. Nothing is resampled. The average loses the count, because $\{a, b\}$ and $\{a, a, b, b\}$ have the same average. If the count matters, `use_length=True` gives the scaled length to the head. I would also check accuracy by length group, because an average over 16 points is noisier than one over 100.
2. **Order not fixed:** The flattened model gives every position its own weights, so a reordered input can get a different score. I would first ask whether the label should change when the points move.
   - If it should not, use the average. A test can shuffle the points and compare the probabilities.
   - If it should, the average is wrong, and so is the shuffle test. `order_matters=True` adds the relative position, from -1 to 1, as one more input of each point. This captures trends and "early against late" patterns. It does not directly compare neighboring points. For local patterns I would use a small recurrent network, a 1D convolution or a Transformer with positions and a padding mask.
   - If the points carry timestamps but arrive shuffled, sort by timestamp first, or use the timestamp as a feature.
3. **Linear model:** It can do the task only if the classes are close to linearly separable in the chosen features. It is still the right first baseline. A small example shows the limit. Take one point with two features, and label it 1 when the signs differ. A linear score $s$ satisfies $s(-1,-1) + s(1,1) = s(-1,1) + s(1,-1)$. Correct labels need the left side to be negative and the right side to be at least 0 at threshold 0.5, which is a contradiction. So a linear model gets at most 3 of these 4 points right. Hand-made features can repair this, because the product of the two features separates the classes. A linear model on summary features is therefore a strong and easily explained choice.
4. **Missing features:** I fill with the training mean and add a flag for each feature.
   - **Why not zero:** Zero is a real value for many features. If a price is near 100, a zero looks like an extreme event. Zero is fine when it is the natural "nothing happened" value, such as a trade count with no trades.
   - **Zero after scaling:** After standard scaling, the mean becomes 0. Filling with 0 after scaling is therefore the same as filling with the mean before scaling.
   - **Why a flag:** The mean alone hides the gap, and the gap may be a signal. One test builds data where only the missing rate differs between the classes, and the model learns it.
   - **Limits of the mean:** It shrinks the spread of the feature and ignores links with other features. For ordered data, carrying the last value forward is an alternative. It must not use future values.
   - **Leakage:** The fill values and scales come from training data only. Padded points must not count in them.
   - **Untrained inputs:** If a feature was never seen in training, its weights are still random. The code keeps that input at 0, so a surprise value has no effect. It does the same for a flag that never changed in training.
5. **Batches:** `pad_batch` makes a rectangle and returns a mask. Two masks exist, and they mean different things. The padding mask says that a point is not real. The missing flag says that a real point lacks one value. The average must divide by the number of real points. Dividing by the padded length would make a prediction depend on the other sequences in the batch.
6. **Score, loss and cut-off:** `choose_threshold` sorts the probabilities and moves the cut-off past one distinct value at a time. It takes $O(m \log m)$ time for $m$ probabilities, while testing each cut-off separately takes $O(m^2)$. Use a validation set for this step and a separate test set for the final number. If the two kinds of error have different costs, replace accuracy with expected cost.
7. **Prove that training is right:** The gradient check changes each weight by a small step and compares the change in loss with the computed gradient. The tests also fit 8 sequences with random labels. A model that cannot memorize 8 examples probably has a bug in its training step.

**Decision tree option:** The candidate in the report started with a Transformer and finished with a decision tree. The interviewer's verdict on that choice is not in the source. A tree on flattened input still needs a fixed length. A tree on summary features handles any length. Good features are the mean, spread, minimum, maximum and missing rate of each feature. With little data, I would expect boosted trees on such features to be a strong baseline.

**PyTorch version:** This is what I would type in the interview. It was not run for this bank, because PyTorch is not installed here.

```python
import torch
from torch import nn

class SetClassifier(nn.Module):
    def __init__(self, features=6, width=32):
        super().__init__()
        self.encoder = nn.Sequential(nn.Linear(2 * features, width), nn.ReLU(), nn.Linear(width, width), nn.ReLU())
        self.head = nn.Sequential(nn.Linear(width + 1, width), nn.ReLU(), nn.Linear(width, 1))

    def forward(self, x, missing, real):
        # x: (batch, points, features), scaled and filled. missing: same shape, bool.
        # real: (batch, points), bool, True for a real point.
        codes = self.encoder(torch.cat([x, missing.float()], dim=-1))
        count = real.sum(dim=1, keepdim=True).clamp(min=1).float()
        pooled = (codes * real.unsqueeze(-1)).sum(dim=1) / count
        length = (count - 58.0) / 42.0                      # maps 16..100 to -1..1
        return self.head(torch.cat([pooled, length], dim=-1)).squeeze(-1)   # raw scores, shape (batch,)

def fit_stats(x, real):                                     # training data only, NaN marks missing
    seen = real.unsqueeze(-1) & ~torch.isnan(x)
    count = seen.sum(dim=(0, 1)).clamp(min=1)
    mean = torch.where(seen, x, 0.0).sum(dim=(0, 1)) / count
    var = torch.where(seen, (x - mean) ** 2, 0.0).sum(dim=(0, 1)) / count
    std = var.sqrt()
    # Rounding can give a constant feature a tiny positive spread, so compare with the mean.
    return mean, torch.where(std > 1e-6 * mean.abs(), std, 1.0)

def prepare(x, mean, std):
    missing = torch.isnan(x)
    return torch.where(missing, 0.0, (x - mean) / std), missing

def train_step(model, optimizer, x, missing, real, y):
    model.train()
    optimizer.zero_grad()
    loss = nn.functional.binary_cross_entropy_with_logits(model(x, missing, real), y.float())
    loss.backward()
    optimizer.step()
    return loss.item()

@torch.no_grad()
def predict(model, x, missing, real, threshold=0.5):
    model.eval()
    return (torch.sigmoid(model(x, missing, real)) >= threshold).long()
```

This short version does not switch off untrained inputs, which `solution.py` does. It also always gives the length to the head. Remove that input if the length should not matter.

**What the bank code shows:** `python3 solution.py` trains on 100 made-up sets of 16 to 100 points, with 10% of the values missing. It picks a threshold on 30 more and reports 0.933 accuracy on a last group of 30. The data is synthetic, so this number shows only that the code learns.

**Practice plan:** The source page suggests three timed drills, which add up to 45 minutes. The round itself left only about 35 minutes for work, so practice cutting scope too.

1. **20 minutes:** Make your own labeled sequences of fixed length and get a baseline to train and predict. Check that each sequence gives one output and that the loss falls on a tiny set.
2. **15 minutes:** Switch to the shared encoder with masked averaging. Try 16 points, 100 points, a mixed batch and additional padding. Add the shuffle check, and say when that check would be wrong.
3. **10 minutes:** Remove some values, add the missing flags, and remove one feature from all training points. Work out the fill values by hand and compare. Then change the held-out data and confirm that the fitted fill values and scales stay the same.

**Pitfalls:**

- **Starting too large:** A Transformer in the first minutes can use up the session. Get a small model running first.
- **Double sigmoid:** The loss with logits applies the sigmoid itself. A second sigmoid still trains, but badly, and it raises no error.
- **Shape mismatch:** Scores of shape `(batch, 1)` and labels of shape `(batch,)` can broadcast to a square in a hand-written loss. Squeeze the scores and check the shape.
- **Dividing by the padded length:** The prediction then depends on the longest sequence in the batch.
- **Imputing before the split:** Test data then leaks into the fill values.
- **NaN checks:** `value == nan` is false even for NaN. One missed NaN spreads to every weight.
- **Huge values:** A finite value such as $10^{200}$ overflows when it is squared for the variance. The bank code rejects values beyond $10^{100}$ in size.
- **Shuffle test on ordered data:** That test is correct only when order should not matter.
- **Chatbot output:** The assistant returns plain text, and the candidate lost several minutes reformatting it. Indentation matters in Python, so ask for small functions and run each one as you paste it.
- **Unexplained code:** Say why you accept each choice that the assistant suggests, and be ready to explain every line.

**How to say it in the interview:**

1. "First I want to know what a point is. If I shuffle the 16 points, should the label change?"
2. "I will make a small labeled toy set and get a flattened baseline to train and predict. That gives us a working program early."
3. "For lengths from 16 to 100, I will share one encoder across points and average over the real points. The size of the result is fixed, and I do not resample."
4. "This average ignores order. If order matters, I will add positions or use a sequence model. If the count matters, I will pass the length."
5. "For missing values, I fill with the training mean and add a flag. Zero can be a real value, so it could mislead the model."
6. "I will check that the model memorizes a tiny set, that padding changes nothing, and that shuffling changes nothing when order should not matter. Then I will report accuracy on held-out data."
