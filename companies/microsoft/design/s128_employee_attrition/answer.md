# s128 answer: Predict employee attrition and explain its drivers

**Reported context:** This is a design-weighted ML round on CodeSignal, in a reported Microsoft interview (Oct 2026). You write pandas code and defend each choice.

**A plan for 60 minutes:** Spend 5 minutes on questions, 5 on inspecting the data, 20 on the pipeline and two models, 10 on metrics and imbalance, 10 on drivers, and 10 on production and drift.

**Say this first:** "I will build a leak-free pipeline, compare a logistic baseline with XGBoost on PR-AUC, and choose a cutoff from what HR can act on. Then I will explain the drivers, and I will keep association separate from cause."

## **Clarify:**

| Question | Choice in this answer | Why it matters |
|---|---|---|
| What decision does the score support? | HR reviews working conditions and offers support | The decision sets the metric and the cutoff. |
| Does attrition include layoffs? | No, only voluntary exits | Layoffs follow a different process. |
| Is there a date on each row? | Not in the exercise file | Without dates, I can only do a random split. |
| When was each column measured? | Before the exit, to be confirmed | A value recorded after the exit leaks the label. |
| How many people can HR review? | The top 10% in the exercise | This gives the operating point. |
| Which attributes may the model use? | Legal and HR decide, starting with `Age` | Age is a protected attribute in many places. |

**Framing:** The exercise is binary classification on one snapshot. The model returns a probability, because both ranking and expected-value decisions need one. In production, the question becomes "Will this person leave voluntarily in the next 6 months, given what we knew on the snapshot date?"

## **Scale:**

**The exercise:**

- 1,500 rows at 15% gives about 225 leavers.
- A 20% test set holds 300 rows and 45 leavers.
- The top 10% of that test set is 30 people. If true precision is 0.5, its standard error is sqrt(0.5 x 0.5 / 30), or about 0.09.
- One test split is therefore too noisy to choose a model. I choose with cross-validation and report an interval on the test set.

**Production, with the assumed 200,000 employees:**

- 200,000 people x 60 monthly snapshots gives 12 million rows.
- 12 million rows x 60 features x 4 bytes gives about 2.9 GB. One machine can train on this.
- One monthly scoring run has 200,000 rows. A batch job is enough, and no online endpoint is needed.
- If 6% leave in 6 months, one window has 12,000 leavers.

**What outreach can achieve:** Suppose 100 HR partners each hold 20 conversations per half year. That is 2,000 people, or 1% of staff. If precision there is 24%, which is 4 times the base rate, HR reaches 480 future leavers. This is 4% of the 12,000. The other 1,520 people would have stayed. So the driver analysis, which can change a policy for everyone, may matter more than the individual list.

## **API:**

The exercise needs three functions: `load(path)`, `preprocess(X)` and `shap_by_column(pipe, X)`. The production service is a batch job with a small read API.

```text
POST /v1/scoring-runs            {snapshot_date, model_version} -> {run_id}
     The pair (snapshot_date, model_version) is the idempotency key.
GET  /v1/scoring-runs/{run_id}   -> {status, row_count, data_checks}
GET  /v1/insights/drivers?org=..&snapshot_date=..
     -> [{factor, direction, mean_abs_shap, group_size}]
     The service refuses any group with fewer than 20 people.
GET  /v1/review-list?snapshot_date=..
     -> [{employee_key, risk_band, top_factors}]
     Only named HR partners can call this, and every call is logged.
```

Managers have no access to individual scores. The review list returns a band, because a figure such as 0.37 looks more exact than it is.

## **Data model:**

| Table | Key | Main fields |
|---|---|---|
| `employee_snapshot` | employee_key, snapshot_date | role, level, pay, overtime, tenure, `known_at` for each source |
| `exit_event` | employee_key, exit_date | voluntary or involuntary, `recorded_at` |
| `training_label` | employee_key, snapshot_date | left_in_6m, label_status |
| `prediction` | employee_key, snapshot_date, model_version | probability, band, top factors |
| `intervention` | employee_key, date | type, assigned arm, outcome |
| `access_log` | log_id | who, what, when, purpose |

**Labels:**

- A row is positive when a voluntary exit falls within 6 months after the snapshot.
- A row is negative only after the full 6 months have passed without an exit. Newer rows are not ready for training.
- An involuntary exit inside the window ends our view of that person. I drop those rows in the first version and check how many there are. A survival model handles them better.

**Features:**

- **Pay:** Use monthly income, pay relative to the median of the same role and level, and months since the last raise.
- **Workload:** Use overtime, its 3-month trend, and travel.
- **Career:** Use tenure, time in role, time since promotion, and a recent change of manager.
- **Context:** Use job role, site, team size and the local job market.
- **Excluded data:** I leave out private messages, health data and leave reasons. Employee ID is dropped because it carries no reusable signal.

**Leakage checks:** Exit interview fields, a final-pay flag and an account closing date all reveal the answer. A single feature with an AUC near 1 is a warning sign.

## **Architecture:**

```text
HR system   Payroll   Time records   Exit records
     \         |          |             /
      v        v          v            v
   +-------------------------------------+
   | Monthly snapshot build              |
   | joins use known_at <= snapshot_date |
   +------------------+------------------+
                      v
        checks: schema, ranges, nulls, PSI ----> stop and alert
                      |
          +-----------+------------+
          v                        v
  +----------------+      +------------------+
  | Training       |      | Batch scoring    |
  | time split     |----->| pinned model and |
  | baseline + XGB | reg- | preprocessing    |
  | calibration    | istry+--------+---------+
  +-------^--------+               |
          |               +--------+---------+
          |               v                  v
          |        group drivers      restricted review list
          |        (20+ people)       (HR partners, logged)
          |                                  |
          |                                  v
          +---- labels after 6 months <-- support offered,
                                          with a random holdout
```

**On Azure:** Azure Data Factory can run the snapshot build, Azure Machine Learning can hold the training jobs and the model registry, and a batch endpoint can score. These names are examples, because the source does not require a platform.

## **Deep dives:**

### 1. The code for the round

The preprocessing sits inside the pipeline. Medians, scales and categories are then learned from training folds only. The grid search also runs inside each outer fold, so tuning does not inflate the score.

```python
import numpy as np
import pandas as pd
import xgboost as xgb
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.model_selection import (GridSearchCV, StratifiedKFold,
                                     cross_val_predict, train_test_split)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

SEED = 0
TARGET = "Attrition"
DROP = ["EmployeeNumber"]                 # an ID carries no reusable signal

def load(path):
    df = pd.read_csv(path, sep="\t")
    df = df.drop_duplicates()
    if not df[TARGET].isin(["Yes", "No"]).all():
        raise ValueError("the target holds a value other than Yes or No")
    y = (df[TARGET] == "Yes").astype(int)
    X = df.drop(columns=[TARGET] + [c for c in DROP if c in df])
    return X, y

def preprocess(X):
    num = X.select_dtypes("number").columns.tolist()
    cat = [c for c in X.columns if c not in num]
    return ColumnTransformer([
        ("num", make_pipeline(SimpleImputer(strategy="median", add_indicator=True),
                              StandardScaler()), num),
        ("cat", make_pipeline(SimpleImputer(strategy="most_frequent"),
                              OneHotEncoder(handle_unknown="ignore",
                                            sparse_output=False)), cat),
    ])

def precision_recall_at_k(y, p, k):
    top = np.argsort(-np.asarray(p))[:k]
    hits = np.asarray(y)[top].sum()
    return hits / k, hits / np.sum(y)

def shap_by_column(pipe, X):
    """Mean absolute SHAP value per ORIGINAL column, in log-odds."""
    prep, model = pipe[0], pipe[-1]
    num, cat = prep.transformers_[0][2], prep.transformers_[1][2]
    flags = prep.named_transformers_["num"][0].indicator_.features_
    levels = prep.named_transformers_["cat"][-1].categories_
    # The original column behind each model input, in output order.
    owner = np.array(list(num) + [num[i] for i in flags]
                     + [c for c, lev in zip(cat, levels) for _ in lev])
    contrib = model.get_booster().predict(
        xgb.DMatrix(prep.transform(X)), pred_contribs=True)[:, :-1]  # drop the bias
    assert len(owner) == contrib.shape[1]
    out = {c: np.abs(contrib[:, owner == c].sum(axis=1)).mean() for c in X.columns}
    return pd.Series(out).sort_values(ascending=False)

X, y = load("attritiondata.tsv")
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, stratify=y,
                                          random_state=SEED)
cv = StratifiedKFold(5, shuffle=True, random_state=SEED)

models = {
    "prior": make_pipeline(preprocess(X), DummyClassifier(strategy="prior")),
    "logistic": GridSearchCV(
        make_pipeline(preprocess(X), LogisticRegression(max_iter=2000)),
        {"logisticregression__C": [0.03, 0.3, 3]}, scoring="average_precision", cv=cv),
    "xgboost": GridSearchCV(
        make_pipeline(preprocess(X), xgb.XGBClassifier(
            learning_rate=0.05, subsample=0.8, colsample_bytree=0.8,
            min_child_weight=5, eval_metric="aucpr", random_state=SEED)),
        {"xgbclassifier__max_depth": [2, 3, 4],
         "xgbclassifier__n_estimators": [100, 250]},
        scoring="average_precision", cv=cv),
}

print(f"rows={len(X)} leavers={y.mean():.3f}")
for name, model in models.items():
    # Nested CV: the grid search runs again inside each outer fold.
    oof = cross_val_predict(model, X_tr, y_tr, cv=cv, method="predict_proba")[:, 1]
    k = len(y_tr) // 10                    # HR can review 10% of staff
    p_at_k, r_at_k = precision_recall_at_k(y_tr, oof, k)
    print(f"{name:9s} PR-AUC={average_precision_score(y_tr, oof):.3f} "
          f"ROC-AUC={roc_auc_score(y_tr, oof):.3f} "
          f"Brier={brier_score_loss(y_tr, oof):.3f} "
          f"P@10%={p_at_k:.2f} R@10%={r_at_k:.2f}")

# After the choice is made on CV, touch the test set once.
CHOSEN = "logistic"
best = {n: m.fit(X_tr, y_tr) for n, m in models.items() if n != "prior"}
p = best[CHOSEN].predict_proba(X_te)[:, 1]
rng = np.random.default_rng(SEED)
boot = [average_precision_score(y_te.values[i], p[i])
        for i in (rng.integers(0, len(p), len(p)) for _ in range(1000))]
print("test PR-AUC", round(average_precision_score(y_te, p), 3),
      "95% interval", np.percentile(boot, [2.5, 97.5]).round(2))
print(shap_by_column(best["xgboost"].best_estimator_, X_te).round(3))
```

**Environment:** The code needs pandas, scikit-learn and XGBoost. It is part of this written answer, so the bank's test runner does not cover it.

**What it printed on synthetic data:** I ran the code on 1,500 synthetic rows with 14.9% leavers. These numbers say nothing about the real interview file.

| Model | PR-AUC | ROC-AUC | Brier | Precision at 10% | Recall at 10% |
|---|---|---|---|---|---|
| Prior only | 0.147 | 0.496 | 0.126 | 0.18 | 0.12 |
| Logistic regression | 0.405 | 0.762 | 0.109 | 0.47 | 0.32 |
| XGBoost | 0.367 | 0.736 | 0.111 | 0.45 | 0.30 |

The prior model gives everyone in a fold the same score, so its 0.18 at 10% comes only from how ties are ordered. Its expected value is the base rate of 0.15.

Logistic regression won, so `CHOSEN` is set to it. Its test PR-AUC was 0.444, with a 95% bootstrap interval of 0.30 to 0.60. This result fits the generator, which is linear in log-odds and has no interactions. The lesson is to run the baseline and accept the result. Real HR data may have interactions that favor trees.

<details>
<summary>The generator for the synthetic file</summary>

```python
import numpy as np, pandas as pd
rng = np.random.default_rng(7)
n = 1500
level = rng.integers(1, 6, n)
role = rng.choice(["Sales", "Engineer", "Support", "Manager"], n, p=[.3, .35, .25, .1])
income = np.round(1500 + 2600 * level + rng.normal(0, 900, n)).clip(1200)
age = rng.integers(20, 61, n)
years = np.minimum(rng.exponential(6, n).round(), age - 18)
ot = rng.choice(["Yes", "No"], n, p=[.28, .72])
z = (-2.75 + 1.4*(ot == "Yes") - 0.00016*(income - 9300) - 0.12*(years - 5)
     + 0.7*(role == "Sales") - 0.02*(age - 40))
y = rng.random(n) < 1/(1 + np.exp(-z))
d = pd.DataFrame(dict(EmployeeNumber=np.arange(n), Age=age, JobRole=role, JobLevel=level,
    MonthlyIncome=income, YearsAtCompany=years, OverTime=ot, Attrition=np.where(y, "Yes", "No")))
d.loc[rng.random(n) < .03, "MonthlyIncome"] = np.nan
d.to_csv("attritiondata.tsv", sep="\t", index=False)
```

</details>

### 2. Model and baseline

| Point | Logistic regression | Gradient-boosted trees |
|---|---|---|
| Shape learned | Linear in log-odds unless I add terms | Curves and interactions |
| Preparation | Needs scaling and one-hot columns | Needs no scaling, and XGBoost handles missing values |
| Small data | Stable | Can overfit without shallow trees |
| Explanation | One coefficient per input | SHAP or partial dependence |
| My use | Baseline, and the final model if it is close | Final model if it wins clearly |

**How XGBoost works:** Each new tree corrects the current model. For log loss, row `i` has gradient `g = p - y` and Hessian `h = p(1 - p)`. A leaf with sums `G` and `H` gets the value `-G / (H + lambda)`. A split is kept when this gain is positive:

```text
gain = 1/2 [ GL^2/(HL+lambda) + GR^2/(HR+lambda) - (GL+GR)^2/(HL+HR+lambda) ] - gamma
```

**Controls:** The learning rate and number of trees trade off against each other. `max_depth` limits interactions. `min_child_weight` is a minimum Hessian sum, and it is not a row count. At p = 0.15, one row adds 0.1275, so a value of 5 needs about 39 rows. Row and column sampling reduce the correlation between trees.

**Encoding:** One-hot columns suit a role column with few values. For a column with hundreds of values, I would use native categorical splits or target encoding computed out of fold. Binning helps a linear model learn a curve. Trees already choose cut points, so they gain little from it.

### 3. Class imbalance

At 15%, the imbalance is moderate. The real limit is the small number of leavers.

1. **Start with no correction:** Log loss on the true mix gives probabilities that match the base rate.
2. **Move the cutoff:** A cutoff of 0.5 has no special meaning. Capacity or cost should set it.
3. **Then test class weights:** I keep them only if the ranking metric improves on validation.
4. **Resample only inside training folds:** Oversampling before the split puts copies of one person on both sides. SMOTE also invents odd mixtures when columns are categorical.

**What weights did in my run:** I compared plain and balanced logistic regression with the default penalty. PR-AUC was 0.387 without weights and 0.389 with them. The mean predicted risk rose from 0.148 to 0.419, while the true rate was 0.148. The Brier score worsened from 0.109 to 0.195. The ranking barely moved, and the probabilities became wrong.

**A repair:** If positives have weight `w`, the weighted model's odds are about `w` times too high. The corrected value is `p = q / (q + w(1 - q))`. I would still check a calibration curve.

### 4. Offline metrics

| Metric | Question it answers | Role |
|---|---|---|
| PR-AUC | How good is the ranking for the rare class? | Main metric for model choice |
| Precision and recall at 10% | What does HR get from its review time? | Operating metric |
| Recall at fixed precision | How many leavers do we find if at least half the flags must be right? | Used when false alarms have a set limit |
| Brier score and calibration curve | Can we read 0.3 as 30%? | Needed for cost decisions |
| ROC-AUC | How often does a leaver rank above a stayer? | Secondary |
| Accuracy | How often is the label right? | Not used |

**Why accuracy fails:** On my test set, a model that always says "stays" gets 85% accuracy and finds nobody.

**A warning about PR-AUC:** Its random baseline equals the share of positives. A score of 0.40 is strong at 15% and weak at 50%. I always report the base rate next to it.

**Choosing a cutoff by cost:** Suppose a conversation costs $200, it prevents 10% of exits, and an exit costs $50,000. These are invented inputs. A conversation pays when `p x 0.10 x 50,000 > 200`, so when `p > 0.04`. Many people pass that bar, so HR capacity sets the real cutoff.

**The production split:** Train on old snapshots, leave a 6-month gap so that label windows do not overlap, and test on later snapshots. Many rows belong to one person, so I resample by employee for intervals. I also report results for people who never appeared in training.

### 5. Drivers and interpretability

**Three views:**

1. **Logistic coefficients:** They give a direction and an odds ratio, with the other inputs held fixed.
2. **Permutation importance:** It shows how much a held-out metric falls when I shuffle one column. I shuffle related columns together.
3. **SHAP values:** Each value is one feature's share of one prediction, relative to the average prediction. For this model the unit is log-odds. The mean absolute value ranks features, and the sign shows direction for each person.

Gain importance is a training statistic. It can favor columns with many possible cut points, so I do not use it for the main claim.

**Report by original column:** One-hot encoding splits `JobRole` into several inputs. I sum their SHAP values for each person first, and then take the mean absolute value.

**What the run showed for XGBoost:** This table shows the SHAP method on the tree model. The chosen logistic model is explained by its own coefficients, and both models put overtime first. The second column refits XGBoost with the settings that the grid search chose for the full data.

| Column | With income | Income removed |
|---|---|---|
| OverTime | 0.590 | 0.608 |
| MonthlyIncome | 0.361 | not used |
| Age | 0.260 | 0.267 |
| YearsAtCompany | 0.254 | 0.262 |
| JobRole | 0.171 | 0.194 |
| JobLevel | 0.169 | 0.462 |

**The trap in this table:** The generator gives job level no direct effect. Level only sets income, and the two have a correlation of 0.97. Once I remove income, level jumps to 0.462. The logistic model even gave level a larger coefficient (-0.31) than income (-0.19). The model cannot tell these two columns apart, so I report "pay and level" as one factor.

**Association is not cause:** SHAP explains the model. It does not say what happens if HR cuts overtime. Busy teams may have both overtime and poor managers. To support a causal claim, I would do these steps:

1. Draw the assumed causes, and choose the confounders to adjust for.
2. Compare similar people with and without overtime, using a doubly robust estimate.
3. Check how strong a hidden cause must be to remove the effect.
4. Run a randomized pilot by team where that is fair and practical.

**What I would tell HR:** "Overtime is the strongest signal in this model, and it stays strong when I drop income. This makes it the first candidate for a pilot. It is not yet proof that less overtime keeps people."

### 6. Online evaluation and feedback loops

**The loop:** The model flags a person, HR helps, and the person stays. The next training set then records a high-risk profile as a stayer. The model learns that the warning signs are safe.

**The fix:** I log every intervention and keep a random holdout that gets the normal HR process. The holdout gives clean labels and measures the effect of the program. Urgent welfare concerns always get help, whatever the arm.

**The experiment:** Teams are the unit, because teammates affect each other. The main metric is the 6-month voluntary exit rate. To detect a fall from 6% to 5%, the usual rule gives `16 x 0.055 x 0.945 / 0.01^2`, or about 8,300 people per arm. With teams of 10 and an intra-team correlation of 0.02, the design effect is 1 + 9 x 0.02 = 1.18. The need rises to about 9,800 per arm. Outreach to 2,000 people cannot show this effect, but a policy pilot can.

**Guardrails:** I watch employee complaints, survey trust scores, opt-outs and gaps between groups.

### 7. Data drift

| Type | Example | Signal | Action |
|---|---|---|---|
| Input drift | A company-wide raise | PSI per feature, new categories | Check the pipeline first, then retrain |
| Base-rate drift | A hiring boom elsewhere raises exits | Mean score against observed exits | Recalibrate |
| Concept drift | Remote work changes what matters | PR-AUC and calibration on mature labels | Retrain with recent data and new features |

Labels take 6 months, so input checks are the early signal and label checks are the proof. Exits after 1 or 2 months give a partial early view.

**PSI needs a noise floor:** I compared 300 test rows with the 1,200 training rows on income. PSI was 0.013. A 10% raise for everyone moved it only to 0.142, which is below the common alarm level of 0.2. Random samples of 300 and 1,000 from one distribution gave 0.039 on average. So I set limits from past months for each feature, and I do not trust one fixed number.

### 8. Safety, privacy and fairness

- **Purpose:** The policy bans use in firing, pay, promotion and hiring. Access rules enforce this limit.
- **Law:** Employment uses of AI can count as high risk, for example under the EU AI Act. Legal review happens before any pilot.
- **Protected attributes:** The exercise code keeps `Age` because the prompt names it as an input. For real use, I train with and without `Age` and compare. Removing it does not remove proxies such as tenure. I keep protected fields in a separate audit store to measure gaps.
- **Fairness checks:** I compare calibration, recall at the cutoff and flag rates by group, with intervals. These goals can conflict when base rates differ, so HR and legal choose the priority with me.
- **Privacy:** Group reports need at least 20 people. The service also blocks pairs of queries whose difference reveals one person.
- **Transparency:** Employees learn that the program exists, what data it uses, and how to raise an objection.

## **Trade-offs:**

| Choice | I pick | Cost of this choice |
|---|---|---|
| Logistic or XGBoost | The simpler one, unless XGBoost wins beyond fold noise | I may miss a small gain. |
| Class weights or a moved cutoff | A moved cutoff | It gives no help if training itself ignores the rare class. |
| Classifier or survival model | A 6-month classifier first | It loses the timing of exits and handles early departures poorly. |
| Batch or online scoring | Monthly batch | A sudden change waits up to a month. |
| Individual list or group insight | Group insight first | HR gets fewer direct actions. |
| Include or drop `Age` | Drop it unless legal approves | Ranking quality may fall a little. |
| Random or time split | Random in the exercise, time in production | The exercise score is likely to be optimistic. |

**When a survival model wins:** A discrete-time hazard model asks for the exit chance in each month. It uses people who have not left yet, and it can treat layoffs as a competing event. I move to it when HR needs timing.

## **Failure modes and monitoring:**

| Failure | How I notice | Response |
|---|---|---|
| A column leaks the label | Validation is suspiciously high, or one feature dominates | Trace `known_at`, remove the column and retrain |
| A payroll feed is late | Null rate or row count check fails | Stop the run and keep last month's results with a date label |
| A new job role appears | Unknown-category count rises | The encoder ignores it, and an alert asks for a review |
| Probabilities drift | Predicted and observed exits differ | Recalibrate on the newest mature window |
| Interventions corrupt labels | Holdout and treated groups differ in calibration | Train with the intervention log, and evaluate on the holdout |
| Drivers change every month | Rank correlation between bootstrap fits is low | Report factor groups, and say that the order is uncertain |
| Someone misuses the list | Unusual reads in the access log | Remove access and investigate |

**Release rule:** A new model runs in shadow for one cycle. It ships only if PR-AUC and calibration hold on mature labels and no group gets clearly worse. The registry keeps the old model for rollback.

## **Follow-ups:**

1. **How does XGBoost choose a split and set a leaf value?** It uses first and second derivatives of the loss. The leaf value is `-G / (H + lambda)`, and the split with the largest regularized gain wins. For missing values, it learns a default direction at each split. My pipeline imputes first, so that both models see the same inputs. I would also test native handling.
2. **When would logistic regression be better?** It is better when data is small, effects are close to linear, or a reviewer must read the whole model. It won on my synthetic file.
3. **Why does accuracy mislead, and which metric replaces it?** "Always stays" scores 85% at a 15% rate. I use PR-AUC to compare rankings, and recall at fixed precision when false alarms have a set limit.
4. **What do weights and resampling break?** They change the class mix that the model sees, so the probabilities shift. I correct or recalibrate them afterward.
5. **Do trees need scaling or binning?** They do not need scaling, because splits depend only on order. I scale in the shared pipeline for the logistic model, and it does no harm to the trees.
6. **How do you split, and where does leakage enter?** I use a stratified split here and a time split with a gap in production. Leakage enters through late fields, preprocessing before the split, duplicates and tuning on the test set.
7. **What does a SHAP value mean?** It is a fair share of the gap between one prediction and the average prediction. Gain importance is one total from training, and it has no direction.
8. **Does a high SHAP value prove cause?** It does not. It describes the model, and a hidden factor can drive both columns. A randomized pilot gives stronger evidence.
9. **How do you detect drift with late labels?** I watch inputs and scores each month, compare early exits with the forecast, and confirm with mature labels after 6 months.
10. **How do you move this to production?** I build point-in-time snapshots, version the whole pipeline, score in batch, check the data before each run, and keep a holdout.
11. **How do you check fairness and limit misuse?** I compare errors and calibration by group, restrict individual access, log every read and ban employment decisions from the scores.

## **What a strong answer shows at each level:**

The source does not tag a level. These bars are the judgment of this bank.

- **Mid level:** The candidate writes a clean pipeline, fits a baseline and XGBoost, rejects accuracy with a reason, and reads feature importance correctly.
- **Senior:** The candidate avoids leakage without a prompt, ties the cutoff to HR capacity, explains what weights do to calibration, reports uncertainty, and handles correlated drivers with care.
- **Principal:** The candidate asks whether an individual score should exist at all. The candidate plans for feedback loops, sizes the experiment, separates prediction from cause, and sets rules for access and legal review.

**Common mistakes:** Candidates often oversample before the split, fit the scaler on all rows, or use 0.5 as the cutoff. Others call SHAP values causes. Many never ask what HR will do with the score.
