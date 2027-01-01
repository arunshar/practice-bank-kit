# a082: Bayesian classifier with decisions under different scenarios

**Metadata:** kind coding | topic classical ML and the bias-variance trade-off | roles Applied Scientist (Ads team) | level L6 | round onsite round 1 with the hiring manager, science application | reported Sep 2026 | mentions 1 | difficulty untagged

**Source:** a reported Amazon interview (Sep 2026). Only a one-sentence summary and a trend-guide title were available. The summary says that the candidate had to write code that builds a classifier with Bayesian methods and then makes decisions under different scenarios. It gives no data, no features and no scenario rules. Everything more specific below was added for this bank, so that you have an exact problem to code and test.

## Problem

An ads team sees a stream of clicks. Each past click has a few categorical features and a true label, such as `valid` or `invalid`. For a new click, the team wants the probability of each label. It then wants an action, and the best action depends on the business situation.

**Part 1, the classifier:** Write a class `BayesClassifier(alpha=1.0)`.

- `fit(rows, labels)` learns from the past rows.
- `posterior(row, priors=None)` returns a dictionary from label to probability.
- `predict(row, priors=None)` returns the most probable label.

Use this model:

- By default, the prior of a label is its share of the training rows. The caller can pass other `priors`.
- Within one label, the features are treated as independent.
- The probability of value $v$ for feature $j$ within label $c$ is $\frac{n_{cjv} + \alpha}{n_{cj} + \alpha (V_j + 1)}$. Here $n_{cjv}$ counts the training rows of label $c$ that have value $v$, and $n_{cj}$ counts the rows of label $c$ where feature $j$ is present. $V_j$ is the number of distinct values of feature $j$ in the training data. The extra 1 stands for all values that training never showed.
- A feature that is `None` is missing. It is left out of the counts and out of the prediction.

**Part 2, the decisions:** A scenario has a cost table and, if needed, its own priors. The entry `costs[action][label]` is the cost of taking that action when that label is the truth. The best action has the smallest expected cost.

- `choose_action(posterior, costs)` returns a `Decision(action, expected_cost)`.
- `decide_scenarios(model, row, scenarios)` returns one decision for each named scenario. Each value in `scenarios` is a `Scenario(costs, priors=None)`.

## Examples

The source shows no examples. All of these were made for this bank, with `alpha = 1`.

| Training row | Label |
|---|---|
| `("mobile", "new")` | valid |
| `("mobile", "new")` | valid |
| `("desktop", "new")` | valid |
| `("desktop", "repeat")` | valid |
| `("mobile", "repeat")` | invalid |
| `("mobile", "repeat")` | invalid |

**Example 1, posterior:** The row `("mobile", "repeat")` gives `valid` = 100/247 = 0.4049 and `invalid` = 147/247 = 0.5951. The prediction is `invalid`.

- For `valid`, the product is 4/6 × 3/7 × 2/7 = 4/49.
- For `invalid`, the product is 2/6 × 3/5 × 3/5 = 3/25.

**Example 2, four scenarios for the same row:**

| Scenario | Costs (valid, invalid) | Priors (valid, invalid) | Action | Expected cost |
|---|---|---|---|---|
| balanced | charge (0, 1), refuse (1, 0) | from training | refuse | 0.4049 |
| protect | charge (0, 1), refuse (5, 0) | from training | charge | 0.5951 |
| review | charge (0, 10), refuse (10, 0), review (1, 1) | from training | review | 1.0 |
| quiet | charge (0, 1), refuse (1, 0) | 0.95, 0.05 | charge | 0.1340 |

**Example 3, a value that training never showed:** The row `("tablet", "new")` gives `valid` = 200/249 and `invalid` = 49/249.

**Example 4, a missing value:** The row `(None, "repeat")` gives `valid` = 20/41 and `invalid` = 21/41.

## Constraints

The source gives no limits. These were chosen for this bank:

- Each training table has at least one row, and every row has the same number of features.
- A row can have 3,000 features, and the probabilities must still be correct.
- There can be any number of labels, actions and scenarios.
- Input that breaks a rule in the Assumptions list raises `ValueError`.

## Variants

The source shows no variants. These three were added for this bank, and `solution.py` implements them all.

1. **More labeled data arrives:** Add `update(rows, labels)` to the class. The result must equal one `fit` on all the rows together. A new label or a new value may appear.
2. **Two labels and two actions:** Write `flag_threshold(false_alarm_cost, miss_cost)`. It returns the probability of the positive label at which flagging and ignoring cost the same. Example 5 is `flag_threshold(1, 1) = 0.5` and `flag_threshold(5, 1) = 5/6`.
3. **Numeric features:** Write `GaussianBayesClassifier(min_variance=1e-9)` with the same `fit`, `posterior` and `predict`. Within one label, each feature follows its own normal distribution. The variance divides by the number of values. Example 6 trains on 1 and 3 with label `low`, and on 7 and 9 with label `high`. The row `[4]` then gives `low` the probability $1/(1 + e^{-6})$ = 0.9975.

## Follow-ups

The report shows no follow-ups for this question. It says only that the interviewer kept pressing with questions. These were added for this bank as likely next ones.

1. The features are clearly not independent. What goes wrong, and what would you do?
2. The training set has 33% invalid clicks, but live traffic has 5%. What changes?
3. The review team can look at only $K$ clicks a day. How do you decide which ones?
4. How would you check that the probabilities are good enough to make decisions with?
5. When would you pick this model over logistic regression or boosted trees?
6. How do you choose `alpha`, and what is the Bayesian meaning of it?
7. You are not sure about the costs or the priors. How do you decide then?

## Assumptions

Each item is a choice made for this bank, because the source leaves all of these points open.

- **Features:** The base problem uses categorical values that are hashable. Values that Python treats as equal, such as `1` and `True`, are the same value.
- **Label order:** The posterior lists labels in the order in which training first showed them.
- **Label tie:** Two probabilities within `1e-9` of each other are tied. The label that training showed first wins.
- **Action tie:** An action is tied with the best one when its expected cost is within `1e-9 * max(1, |best|)` of the best cost. The action listed first in the table wins.
- **Exactly at the threshold:** Flagging and ignoring cost the same there, so the action tie rule decides.
- **Priors:** They must cover exactly the training labels, be at least 0, and sum to 1 within `1e-9`. A prior of 0 is allowed and gives that label the probability 0.
- **Costs:** Each action needs one finite cost for each label and no others. A negative cost is a gain. An empty cost table raises `ValueError`.
- **Posterior given to `choose_action`:** Its probabilities must be finite numbers that are at least 0 and sum to 1 within `1e-9`. Any other posterior raises `ValueError`.
- **Threshold costs:** `flag_threshold` needs two finite costs that are at least 0, and at least one of them must be above 0. Other values raise `ValueError`.
- **No scenarios:** The answer is an empty dictionary.
- **No usable features:** If a row has no features, or all of them are missing, the posterior equals the prior.
- **Alpha:** It must be a finite number above 0.
- **Repeated training:** `fit` forgets earlier data and `update` keeps it. A call that raises `ValueError` leaves the model as it was.
- **Bad rows:** A row of the wrong length, a string used as a row, a NaN value, an unhashable value, or a `None` label raises `ValueError`. So does a prediction before training.
- **Numeric features:** Values must be finite with an absolute value of at most `1e100`, and booleans are rejected. A variance below `min_variance` is raised to it. Each label needs at least one present value for each feature. With a tiny `min_variance`, a far point can have a density that rounds to 0 for every possible label, and that raises `ValueError`.
