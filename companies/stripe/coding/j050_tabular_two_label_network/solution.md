# j050: Neural network with two labels on tabular data (solution)

The reported round lets you use PyTorch or TensorFlow. The end of this file has a PyTorch version for that round. The standard-library code in `solution.py` shows what the library does for you, and the tests check it.

**Clarifying questions:**
- What are the two targets, and is each one a number or a category? This decides the output and the loss of each target. I assume one number and one yes/no label.
- Are the targets related? This decides whether they should share layers.
- Can a row have one target and lack the other? This decides whether I need a mask in the loss.
- When does each target become known? A merchant who has not left yet may still leave, so a recent "no" may only mean "not yet".
- Which columns exist at prediction time? A column that is filled in after the outcome leaks the answer.
- What does each kind of mistake cost? The answer picks the metric and the threshold.

**Brute force:** Build the network and its loss first. Then nudge each parameter up and down by a small step, and measure how the loss changes. Let $n$ be the number of rows, $d$ the number of features, $h$ the hidden size and $C$ the total number of output units. The network has $P = hd + h + Ch + C$ parameters. One loss costs $O(nP)$, so this gradient costs $O(nP^2)$. It is too slow for training, but it is easy to trust. The tests use it to check the fast gradient.

**Optimal approach:** The steps follow the round. The interviewer grades the reason for each choice, so say the reason before you type.

*Step 1, explore.* Say the number of rows and columns, the share of missing cells per column, the type of each column, and the type and spread of each target. Follow-up 5 lists what each finding changes.

*Step 2, split first.* Take 20% of the rows for testing and keep the share of the yes/no label equal on both sides. Everything after this step learns from the training rows only. That rule covers the median, the mean, the deviation, the category list, the choice of columns and the scale of the target. A median from all rows would carry information from the test rows into training.

*Step 3, choose the columns.*

| column | decision | reason |
|---|---|---|
| ID or row number | drop | it names a row, and it says nothing about a new one |
| date or field written after the outcome | drop | it leaks the answer, and it will not exist at prediction time |
| constant column | drop | it cannot separate any two rows |
| two columns with a correlation above 0.95 | keep one | the second adds weights and almost no information |
| text category | one-hot columns | codes such as 1, 2 and 3 would claim that one country is larger than another |
| number | scale it | columns in the same range train at a similar speed |

*Step 4, handle missing cells.*

| choice | when it fits | what it costs |
|---|---|---|
| drop the rows | fewer than about 5% of rows have a gap | you lose data, and the kept rows may differ from live traffic |
| fill with the median or the mean | a numeric column with random gaps | the column gets a spike at one value, and its spread shrinks |
| fill with the most common value | a category column with few gaps | the common value becomes too common |
| fill and add a flag | the gap itself may carry meaning | one more column per input column |

The code uses the median plus a flag for numbers. The median moves less than the mean when a few amounts are extreme. For categories, one extra position takes missing and unseen values, so the code never claims that an unknown country is the most common one.

*Step 5, build the network.* Three structures are possible.

| structure | when it fits |
|---|---|
| shared hidden layers and one head per target | the targets are related, so one can help the other |
| two separate networks | the targets have little in common, or they are trained on different schedules |
| one output layer with one loss function | both targets have the same type |

For a number and a yes/no label, I share the hidden layer and give each target its own head and its own loss. For a row $x$, compute $a = \max(0, Wx + b)$ and then one raw output $z_j = v_j \cdot a + c_j$ per target.

- The number uses $z_1$ as it is, and its loss is $(z_1 - y_1)^2$.
- The yes/no label uses $\sigma(z_2)$. Its loss is $\log(1 + e^{-z_2})$ for a positive row and $\log(1 + e^{z_2})$ for a negative row. The form $\max(z, 0) + \log(1 + e^{-|z|})$ avoids overflow.

*Step 6, run backward.* The chain rule gives every derivative in one pass, because all parameters share the same intermediate values.

1. The slope at the number is $\delta_1 = 2(z_1 - y_1)$, and the slope at the label is $\delta_2 = \sigma(z_2) - y_2$.
2. The gradient of $v_j$ is $\delta_j a$, and the gradient of $c_j$ is $\delta_j$.
3. Hidden unit $k$ receives $s_k = \sum_j \delta_j v_{jk}$. When $a_k > 0$, the gradient of row $k$ of $W$ is $s_k x$. This sum is the main idea of the question. Both targets teach the same hidden layer through it.

*Step 7, scale the number.* The slope of the cross-entropy is never larger than 1 in size. The slope of the squared error grows with the unit of the target. A volume of 5,000 dollars gives a slope near $-10{,}000$ at the start, so the sum $s_k$ holds almost nothing from the label. `TargetScaler` brings the number to mean 0 and deviation 1, and the two slopes then have a similar size.

*Step 8, train and check.* Update with Adam in shuffled batches, and record the loss after each epoch, so that a broken run is visible early. Turn the predicted numbers back into dollars before you report the MSE. Compare $R^2$ with 0, which is the score of always predicting the mean of the scored targets. Compare the accuracy with the share of the more common label.

**Worked check:** In Example 4 the hidden values are $(2, 0)$. The outputs are $2$ and $0.5 \cdot 2 - 1 = 0$, so the predictions are $2$ and $\sigma(0) = 0.5$. The loss is $(2 - 3)^2 + \ln 2 = 1.6931$. The slopes are $\delta_1 = 2(2 - 3) = -2$ and $\delta_2 = 0.5 - 1 = -0.5$. Unit 1 receives $-2 \cdot 1 + (-0.5) \cdot 0.5 = -2.25$, so its weight gradient is $-2.25 \cdot (2, -5) = (-4.5, 11.25)$. Unit 2 is inactive, so its weight gradient is zero.

**Why it is optimal:** The claim here is only about the cost of the gradient. The backward pass does a constant number of extra multiplications for each multiplication in the forward pass, so the gradient costs the same order as the loss itself. Any exact method must also read all $nd$ inputs, because with one active hidden unit and nonzero weights and slopes, a change in any one entry changes the loss. It must write $P$ numbers as well. That proves a lower bound of $\Omega(nd + P)$. Our $O(nP)$ is above this bound, and I do not claim that the gap cannot be closed. Nothing here shows that this network is the most accurate model for the table.

**Complexity:** Let $q$ be the number of numeric columns that `select_numeric` checks.

| step | time | extra space |
|---|---|---|
| `split_rows` | $O(n \log n)$ | $O(n)$ |
| `select_numeric` | $O(nq^2)$ | $O(nq)$ |
| `TableEncoder` | $O(n \log n)$ per column, plus the size of the output | the output |
| `TargetScaler` | $O(n)$ | the output |
| `loss`, `gradient`, one epoch of `fit` | $O(nP)$, plus $O(P)$ per batch for the update | $O(n + P)$ |
| `predict` | $O(nP)$ | the output |
| `regression_scores`, `classification_scores` | $O(n)$ | $O(n)$ |
| `average_precision` | $O(n \log n)$ | $O(n)$ |

**Variants:**

1. *Raw against scaled target.* The helper `compare_scaling(seed)` in the test file makes up 400 merchants and trains both versions with 8 hidden units for 60 epochs. I ran it for the seeds 0 to 4, and this table shows the range over the five runs on the test rows.

| measurement | raw dollars | scaled target |
|---|---|---|
| hidden-layer gradient of the number, divided by that of the label, before training | about 17,000 to 51,000 | about 3 to 7 |
| $R^2$ of the number | $-2.81$ to $-2.26$ | 0.78 to 0.88 |
| F1 of the label | 0.73 to 0.91 | 0.84 to 0.95 |

   The raw network never learned the number. Adam changes each weight by about the learning rate per step, so the output needs many more steps to reach thousands. The label did better with scaling in three runs, tied in one and did worse in one. It did not collapse, because its own head still learned and because both targets depend on the same inputs here. Scaling the target does not change $R^2$ by itself, since $R^2$ has no unit. It changes how well the training goes.

2. *Two yes/no labels.* Both heads use a sigmoid and cross-entropy, and both slopes are $\sigma(z_j) - y_j$. Here one output layer with two units and one loss function is enough. Split by the pair of labels, because a split on one label alone could leave the test rows without any positive of the other. In Example 6 the hidden values are $(\ln 3, 0)$, so the probabilities are $0.75$ and $0.5$, and the slopes are $-0.25$ and $0.5$.
3. *Missing labels.* Skip the unknown target in the loss and in the backward pass. Divide the sum of each target by its own count of known rows. Filling an unknown label with 0 would teach the network that the event did not happen. A small batch can hold very few known rows for one target, and its average is then noisy. Larger batches help.
4. *Rare positives and unequal targets.* The positive weight $w$ multiplies the loss of positive rows, so the slope of a positive row becomes $-w\,\sigma(-z)$. The loss weight multiplies everything for that target. A positive weight also shifts the output. In the ideal case it multiplies the odds by $w$. An output $q$ then maps back to the probability $p = q / (q + w(1 - q))$. Average precision judges the ranking without a threshold, and a random ranking scores close to the share of positives.
5. *A label with several classes.* The output becomes $k$ logits with a softmax. The loss is $-\log p_y$, and the slope is $p - e_y$, where $e_y$ is 1 at the true class and 0 elsewhere. The shared layer still adds up all incoming signals, so the rest of the code does not change.

**Follow-ups:**

1. *How would you improve the settings?* I would cut a validation set out of the training rows and keep the test rows for one final check. I tune the learning rate first, on a log scale from about 0.0001 to 0.01, because it matters most. Then I try 64 or 128 units, one or two layers, dropout from 0 to 0.3, and a few values of weight decay. Random search covers this space better than a full grid for the same number of runs. I stop each run early when its validation score stops improving. I also repeat the best settings with a few seeds, because a small gain can be noise.
2. *What if one target is much harder?* I first ask why. The label may be noisy, rare or not final yet, and then more training does not help. I compare each head with a simple model for that target alone. If sharing hurts the hard target, I give it its own hidden layer or a separate network. I can also raise its loss weight, but I watch the easy target while I do so. Each head keeps the weights from its own best epoch. If the simple model is as good as the network, I report that limit honestly.
3. *What changes with 10 times more rows?* The model and the metrics stay the same. I would read the data in batches from a columnar file, compute the means in chunks, and use an approximate median when a sort does not fit in memory. Training moves to a GPU with larger batches, and the learning rate is tuned again. More rows support a wider network and need fewer epochs. Before I pay for that, I train on 10%, 30% and 100% of the current rows. If the score is flat, more rows will not help much and better features might.
4. *How would you watch the live model?* Before launch I check that offline and online features match for the same merchant, and I run the model in shadow mode. After launch I track the share of missing and unseen values, the distribution of each feature, and the distribution of both outputs. These signals are available at once. The true targets arrive weeks later, and then I compute MSE, F1 and calibration per country and merchant size. I also watch latency and errors. An alert names an owner, and the old model stays ready for a rollback. If the product acts on a prediction, I keep a small random group without the action, because otherwise the action changes the labels.
5. *Which parts of the data would you look at first?* I would spend the first five to eight minutes here, and I would say what each finding changes.

| check | what it changes |
|---|---|
| Column types, and numbers stored as text | parsing rules |
| Share of missing cells, per label value | whether the missing flag carries signal |
| Repeated rows, and many rows per merchant | split by merchant, so one merchant is not on both sides |
| Range and skew of the numeric target | scaling, or a signed log before scaling |
| Number of distinct values per category | one-hot columns or an embedding |
| Share of positives of the yes/no label | metric, positive weight and threshold |
| Relation between the two targets | whether a shared network is likely to help |
| Time range and target delay | split by time, and drop rows whose target is not final |
| One column that predicts a target almost perfectly | a likely leak, so ask when that column is written |

6. *One network or two?* Two related targets can share useful hidden features, and the target with more known rows then helps the other. One model is also cheaper to serve. I would use two networks when the targets need different features, when they are retrained on different schedules, or when one target gets worse in the shared model. I would train both options and compare each target.
7. *How do you choose the loss weights?* I scale the number first, because that removes most of the imbalance. Then I start at 1 and 1, and I look at the gradient that each loss sends to the shared layer. I try a few ratios and compare the validation metrics of each target. The total loss cannot be compared across different weights, because the weights change its scale. The business cost decides which target may lose a little.
8. *How do you know the gradient is right?* I compare it with finite differences on a tiny random network. I also check that the network can overfit four rows, because a model that cannot do that usually has a bug. The tests here do both. A ReLU kink very near zero can cause a false alarm in the first check, so I use random inputs and a small step.
9. *What changes at 1% positives?* Accuracy becomes useless, because a constant "no" scores 99%. I report average precision, and recall at a fixed review budget. I use larger batches or a positive weight, and I keep the test set at its natural rate. I choose the threshold from costs. With calibrated probabilities, acting pays when $p\,c_{miss} > (1 - p)\,c_{act}$, so the threshold is $c_{act} / (c_{act} + c_{miss})$.
10. *Would you use a neural network at all?* I would first train a linear model and gradient-boosted trees for each target. Boosted trees are often a strong choice on small and medium tables, and they need less scaling work. A network is attractive when there are many rows, several targets, large categorical columns, or text and sequence inputs. If the trees win on validation, I would say so and ship them.
11. *How do you limit overfitting?* I keep the hidden layer small and stop when the validation metric stops improving. Weight decay and dropout come next. I select settings on validation data and touch the test set once.
12. *What about 50,000 values in one column?* One-hot columns would add 50,000 weights for each hidden unit, and most values would be rare. I would group rare values and learn an embedding, which is a short trained vector per value. Hashing is a simpler fallback. An encoding built from label averages must be computed out of fold, because otherwise each row sees its own label.

**Pitfalls:**
- Fitting the median, the scaler or the category list on all rows leaks test data into training. Split first.
- Training on a target in dollars next to a yes/no label lets one loss drown the other.
- Reporting the MSE of scaled predictions gives a number with no useful unit. Restore the predictions first.
- Putting a sigmoid on the numeric output limits it to values between 0 and 1.
- Applying a sigmoid in the model and then using a loss that applies it again trains the wrong function and raises no error.
- In PyTorch, `MSELoss` with a target of shape `(n,)` and an output of shape `(n, 1)` broadcasts both to an `(n, n)` table. The code only prints a warning, and the loss is wrong.
- Overwriting the signal from target 1 with the signal from target 2 at the shared layer is a common bug. The two signals must be added.
- Starting all weights at the same value keeps all hidden units identical, so the layer behaves like one unit.
- Computing $\log(\sigma(z))$ directly fails at $z = -1000$, because the sigmoid rounds to 0.
- Two rows always give a correlation of 1 or $-1$ when both columns vary, so a column with few shared rows must not be dropped for that reason.
- `50 * 0.29` is slightly below 14.5 in floating point, so a plain half-up rounding of a split count gives 14. The code uses an exact fraction.
- A softmax across two yes/no labels is wrong. The labels are not exclusive, so each one needs its own sigmoid.
- Label $-1$ is a common code for "unknown", and it would silently select the last class. The code raises `ValueError`.
- The text `NA` can be a real country code. The code treats it as missing only in numeric columns.

**How to say it in the interview:**
1. "I will confirm the type of each target, whether a target can be missing, and which columns exist at prediction time."
2. "The table has this many rows and columns. These columns have gaps, these hold text, and one target is a number while the other is yes or no."
3. "I split first, 80 to 20, and I fit every cleaning step on the training rows only."
4. "I drop the ID, the constant column and the near copy. I fill numbers with the median and add a flag, because a gap may mean something."
5. "The targets are related, so they share the hidden layers. Each one has its own head and its own loss, which are squared error and cross-entropy."
6. "I scale the numeric target. Without that, its loss is millions of times larger for dollar amounts, and the shared layer ignores the label."
7. "Before real training, I will overfit a tiny batch. If that fails, I look for a bug before I tune anything."
8. "I report MSE and R squared in dollars, and accuracy and F1 for the label, next to a simple baseline."

**Practice before the round:** The source suggests three exercises. Build the whole path on a small public table in 45 minutes, with only the official documentation. Write the network with two heads from memory, and explain the two separate losses aloud. Then train with and without scaling the number, as in Variant 1.

**PyTorch version:** I did not run this code, because the Python that runs this bank has neither PyTorch nor scikit-learn. I checked only that it is valid Python. It expects a table `df` with the numeric target `volume` and the 0/1 label `churn`.

```python
import torch
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.metrics import accuracy_score, f1_score, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from torch import nn

NUMERIC, CATEGORICAL = ["size", "age"], ["country"]  # IDs and leaks are left out

train, test = train_test_split(df, test_size=0.2, random_state=0, stratify=df["churn"])
encoder = ColumnTransformer([
    ("num", make_pipeline(SimpleImputer(strategy="median", add_indicator=True),
                          StandardScaler()), NUMERIC),
    ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CATEGORICAL),
])
scaler = StandardScaler().fit(train[["volume"]])

def tensor(array):
    return torch.as_tensor(array, dtype=torch.float32)

x_train = tensor(encoder.fit_transform(train))
x_test = tensor(encoder.transform(test))
volume = tensor(scaler.transform(train[["volume"]]))  # shape (n, 1)
churn = tensor(train[["churn"]].to_numpy())           # shape (n, 1)

class TwoHeadNet(nn.Module):
    def __init__(self, n_features, hidden=64, dropout=0.1):
        super().__init__()
        self.shared = nn.Sequential(
            nn.Linear(n_features, hidden), nn.ReLU(), nn.Dropout(dropout),
            nn.Linear(hidden, hidden), nn.ReLU(),
        )
        self.volume = nn.Linear(hidden, 1)
        self.churn = nn.Linear(hidden, 1)  # a logit, with no sigmoid here

    def forward(self, x):
        hidden = self.shared(x)
        return self.volume(hidden), self.churn(hidden)

model = TwoHeadNet(x_train.shape[1])
optimizer = torch.optim.Adam(model.parameters(), lr=1e-3)
squared_error, cross_entropy = nn.MSELoss(), nn.BCEWithLogitsLoss()
rows = torch.utils.data.TensorDataset(x_train, volume, churn)
loader = torch.utils.data.DataLoader(rows, batch_size=32, shuffle=True)

for epoch in range(1, 101):
    model.train()
    total = 0.0
    for x, y_volume, y_churn in loader:
        optimizer.zero_grad()
        z_volume, z_churn = model(x)
        loss = squared_error(z_volume, y_volume) + cross_entropy(z_churn, y_churn)
        loss.backward()
        optimizer.step()
        total += loss.item() * len(x)
    if epoch % 20 == 0:
        print(epoch, total / len(rows))

model.eval()  # turns dropout off for the test rows
with torch.no_grad():
    z_volume, z_churn = model(x_test)
dollars = scaler.inverse_transform(z_volume.numpy())
guess = (torch.sigmoid(z_churn) > 0.5).int().numpy().ravel()
print("MSE", mean_squared_error(test["volume"], dollars), "R2", r2_score(test["volume"], dollars))
print("accuracy", accuracy_score(test["churn"], guess), "F1", f1_score(test["churn"], guess))
```

Three details matter here. The churn head returns a logit, because the loss function applies the sigmoid itself. Both targets have the shape `(n, 1)`, which matches the heads. The encoder and the scaler see only the training rows when they are fitted.

**Keras version of the same network:** The source also allows TensorFlow. Keras needs no training loop, because each named output gets its own loss and the library adds them. I did not run this code either, and it reuses `x_train`, `volume` and `churn` from above.

```python
from tensorflow import keras

inputs = keras.Input(shape=(x_train.shape[1],))
hidden = keras.layers.Dense(64, activation="relu")(inputs)
hidden = keras.layers.Dropout(0.1)(hidden)
hidden = keras.layers.Dense(64, activation="relu")(hidden)
model = keras.Model(inputs, {
    "volume": keras.layers.Dense(1, name="volume")(hidden),
    "churn": keras.layers.Dense(1, name="churn")(hidden),  # a logit again
})
model.compile(
    optimizer="adam",
    loss={"volume": "mse", "churn": keras.losses.BinaryCrossentropy(from_logits=True)},
    metrics={"volume": ["mae"], "churn": [keras.metrics.BinaryAccuracy(threshold=0.0)]},
)
model.fit(x_train.numpy(), {"volume": volume.numpy(), "churn": churn.numpy()},
          epochs=100, batch_size=32, verbose=0)
```

The accuracy threshold is 0, because a logit of 0 means a probability of 0.5.
