# d043 answer bank: ML knowledge and discussion round

## How to run the hour

- **Order of an answer:** Start with one plain sentence, then a delivery example, and then the formula if the interviewer wants it.
- **Depth:** Stop after about 60 to 90 seconds and let the interviewer choose the next step.
- **Backend interviewer:** Explain the idea with counts and examples first. Offer the math instead of starting with it.
- **Marketplace habit:** For every method, say what happens when customers share the same dashers and restaurants.
- **Numbers:** The worked numbers below are practice data. They are not DoorDash results.

## Part A: A/B testing

### 1. Hypothesis and test plan

**One breath:** I name the change, the population, the primary metric, the expected direction, the reason and the launch rule before the test starts.

**Math:** For a primary metric with means $\mu_T$ and $\mu_C$, the test compares

$$
H_0: \mu_T - \mu_C = 0 \qquad H_1: \mu_T - \mu_C \neq 0
$$

**Intuition:** A plan written in advance stops us from searching for a metric that happened to move. A good example is this: "Showing a more accurate ETA to search users will raise orders per user, because fewer users will leave at checkout. Cancellations must not rise by more than the agreed margin."

**Next follow-up:** What is the randomization unit?

**Answer:** I use the user when one user's treatment does not affect others. The analysis unit should match it. If I randomize users but analyze sessions, sessions from one user are correlated, so a simple standard error is too small. I then use user-level totals, the delta method or a clustered error.

### 2. Power and minimum detectable effect

**One breath:** Power is the chance that the test detects a real effect of a given size. The MDE is the smallest true effect that the test can detect with the chosen power.

**Math:** With equal arms, per-user variance $\sigma^2$ and absolute effect $\delta$, the users needed per arm are

$$
n = \frac{2\sigma^2\,(z_{1-\alpha/2}+z_{1-\beta})^2}{\delta^2}
$$

The same formula solved for the effect gives

$$
\mathrm{MDE} = (z_{1-\alpha/2}+z_{1-\beta})\sqrt{\frac{2\sigma^2}{n}}
$$

At a 5 percent level and 80 percent power, $2(1.96+0.84)^2 \approx 15.7$, so $n \approx 16\sigma^2/\delta^2$.

**Worked example:** The baseline is $p=0.10$, so $\sigma^2=p(1-p)=0.09$. A 2 percent relative lift is $\delta=0.002$. The test needs about $15.7 \times 0.09/0.002^2 \approx 353{,}000$ users per arm. With only 100,000 users per arm, the MDE is about 0.38 percentage points, or 3.8 percent relative.

**Intuition:** Noise falls with the square root of the sample. An effect that is half as large therefore needs four times as many users.

**Next follow-up:** The test needs six weeks and we have two. What do you do?

**Answer:** I first reduce variance with CUPED or a less noisy metric. I can also analyze only users who could have seen the change, or give the test more traffic. I may accept a larger MDE if a smaller effect would not change the decision. I would not stop as soon as the result looks significant.

### 3. CUPED and variance reduction

**One breath:** CUPED uses each user's behavior before the test to remove predictable noise from the metric. It leaves the expected treatment effect the same.

**Math:** Let $Y$ be the metric and $X$ be the same user's value before the test. Then

$$
Y^{cv} = Y - \theta\,(X-\bar X), \qquad \theta = \frac{\operatorname{Cov}(X,Y)}{\operatorname{Var}(X)}
$$

$$
\operatorname{Var}(Y^{cv}) = (1-\rho^2)\operatorname{Var}(Y)
$$

Here $\rho$ is the correlation of $X$ and $Y$. If $\rho=0.5$, variance falls by 25 percent. The test in the last example then needs about 265,000 users per arm.

**Intuition:** A person who orders every day will probably order this week in either arm. CUPED subtracts that habit and leaves a clearer view of the change.

**Next follow-up:** Which covariates are unsafe, and what about new users?

**Answer:** The treatment must not be able to affect $X$. A measure taken during the test can remove part of the real effect or add bias. New users have no history, so I give them a constant value and add an indicator for missing history. Other options are stratification, regression adjustment, and capping extreme order values. Capping changes the metric slightly, so I fix the cap in advance.

### 4. Confidence intervals and p-values

**One breath:** A 95 percent confidence interval comes from a procedure that covers the true effect in 95 percent of repeated experiments. It shows the size of the effect and our uncertainty.

**Math:** For a difference in conversion rates,

$$
(\hat p_T-\hat p_C) \pm 1.96\sqrt{\frac{\hat p_T(1-\hat p_T)}{n_T}+\frac{\hat p_C(1-\hat p_C)}{n_C}}
$$

**Worked example:** The rates are 10.25 percent and 10.00 percent with 200,000 users in each arm. The difference is 0.25 points and the standard error is about 0.095 points. The interval runs from 0.06 to 0.44 points, and the p-value is about 0.009.

**Intuition:** This result rules out zero, but the lift could be tiny or large. I compare the whole interval with the smallest lift that pays for the change.

**Next follow-up:** The interval includes zero. Does the feature have no effect?

**Answer:** No. A wide interval means that the test was not informative. A narrow interval around zero means that any effect is small. I look at whether the interval excludes effects that matter to the business.

**Second follow-up:** Can I check the result every day and stop when it is significant?

**Answer:** A fixed-sample test does not allow that, because each look adds another chance of a false positive. I would use a sequential method, such as a group sequential boundary or an always-valid interval.

## Part B: Ranking metrics

### 5. CTR, CVR and revenue per session

**One breath:** CTR measures interest, CVR measures whether interest becomes an order, and revenue per session measures the value of the visit. I use the metric closest to the business goal as primary and the others as diagnostics.

**Math:** Let CVR be orders per click and AOV be average order value. With pooled rates,

$$
\frac{\text{revenue}}{\text{session}} = \frac{\text{impressions}}{\text{session}} \times \mathrm{CTR} \times \mathrm{CVR} \times \mathrm{AOV}
$$

For a ratio $R=\bar Y/\bar X$ computed from user totals, the delta method gives

$$
\operatorname{Var}(R) \approx \frac{1}{n\,\mu_X^2}\left(\sigma_Y^2 - 2R\,\sigma_{XY} + R^2\sigma_X^2\right)
$$

**Intuition:** A tempting photo can raise CTR and lower CVR, because people click and then see a long wait. Revenue per session sees both effects, but a few large orders make it noisy.

**Next follow-up:** CTR rose and CVR fell. Is that bad?

**Answer:** It depends on orders per user or per session. The new clicks may come from less certain customers, which lowers CVR even when total orders rise. If total orders are flat, the ranker is attracting clicks that do not help.

**Second follow-up:** What is wrong with revenue per session as the only target?

**Answer:** It favors expensive restaurants and ignores late orders, refunds and return visits. The number of sessions can also change with treatment. I pair it with orders per user, retention and delivery quality.

### 6. AUC and NDCG

**One breath:** AUC measures how often a positive item scores above a negative one. NDCG measures the quality of an ordered list and gives the top positions more weight.

**Math:**

$$
\mathrm{AUC} = P(s^+ > s^-) + \tfrac12 P(s^+ = s^-)
$$

$$
\mathrm{DCG@}k = \sum_{i=1}^{k}\frac{2^{rel_i}-1}{\log_2(i+1)}, \qquad \mathrm{NDCG@}k=\frac{\mathrm{DCG@}k}{\mathrm{IDCG@}k}
$$

**Worked example:** The grades are 3, 2, 0, 1. The DCG is $7+1.893+0+0.431=9.323$. The ideal order 3, 2, 1, 0 has a DCG of 9.393, so NDCG is about 0.993. The mistake is near the bottom, so it costs little.

**Intuition:** Global AUC can rise because the model separates hungry users from casual users. That does not improve the order of restaurants for one user. NDCG per request, or AUC computed inside each request, is closer to the real task.

**Next follow-up:** Can AUC be high while predicted probabilities are wrong?

**Answer:** Yes. AUC depends only on order, so any strictly increasing change of the scores keeps it the same. Calibration matters when I multiply a probability by order value, subtract a delay cost or run an ad auction. I then check log loss and a reliability plot.

### 7. Offline metrics and online conversion

**One breath:** Offline metrics are a filter for ideas, and the online test makes the decision. I check across past launches whether offline gains predicted online gains.

**Math:** If the logging policy $\mu$ recorded its action probabilities, inverse propensity scoring estimates the value of a new policy $\pi$:

$$
\hat V(\pi)=\frac1n\sum_{i=1}^{n}\frac{\pi(a_i\mid x_i)}{\mu(a_i\mid x_i)}\,r_i
$$

This needs $\mu(a\mid x)>0$ wherever $\pi(a\mid x)>0$.

**Intuition:** The logs show clicks only on items that the old ranker displayed. A new ranker may choose good restaurants that nobody saw, and offline NDCG can score them as failures.

**Next follow-up:** How do you correct for position bias?

**Answer:** People see the top items more often. I can estimate the chance that each position is examined from a small randomized swap experiment, and then weight clicks by its inverse. Another choice is to give position to the model in training and fix it to one value when serving. I clip large weights, which adds some bias and removes a lot of variance.

## Part C: Several goals in one ranker

### 8. Two heads plus lambda

**One breath:** One shared model predicts conversion and delivery time with separate heads. A simple scoring rule then combines the predictions, and lambda sets the trade.

**Math:** For user $u$ and restaurant $r$,

$$
\mathrm{score}(u,r)=\hat p_{\text{order}}(u,r)-\lambda\,\hat t_{\text{delivery}}(u,r)
$$

**Worked example:** A has $\hat p=0.12$ and 45 minutes. B has $\hat p=0.10$ and 25 minutes. The scores are equal when $\lambda=(0.12-0.10)/(45-25)=0.001$ per minute. A smaller lambda ranks A first, and a larger lambda ranks B first.

**Intuition:** Lambda is a price for one minute of waiting, in units of order probability. The business can change that price without training the model again.

**Next follow-up:** How do you choose lambda?

**Answer:** I replay logged requests for a grid of values and draw the frontier of conversion against delivery time. I remove values that are worse on both goals and test two or three of the rest online. The launch rule can be the highest orders per user with a limit on lateness. I check the prediction scales again after each model release, because a scale change alters the meaning of lambda.

**Second follow-up:** Does ETA not already affect conversion?

**Answer:** It does when ETA is a feature of the conversion head. The extra term then covers costs that conversion misses, such as late orders, refunds and lost return visits. I would say this clearly so that I do not count the same cost twice by accident.

### 9. Joint loss

**One breath:** A joint loss trains one model on a weighted sum of task losses. It controls what the shared layers learn, while lambda in the score controls the final trade.

**Math:**

$$
\mathcal L = w_1\,\mathcal L_{\text{order}} + w_2\,\mathcal L_{\text{time}} + w_3\,\mathcal L_{\text{rank}}
$$

One way to learn the balance uses a noise parameter for each task. For regression tasks it is

$$
\mathcal L=\sum_k \left(\frac{1}{2\sigma_k^2}\mathcal L_k+\log\sigma_k\right)
$$

**Intuition:** Related tasks can help each other, because clicks are common and orders are rare. Unrelated tasks can pull the shared layers in different directions. That is called negative transfer.

**Next follow-up:** Which one would you launch?

**Answer:** I start with two heads and a scoring rule, because it is easy to tune and debug. Two heads can still be trained with a joint loss, so the two ideas work together. I move to one joint ranking objective when the trade is stable and the direct objective wins online. The cost is that every new business weight then needs new training.

**Second follow-up:** How do you see and fix negative transfer?

**Answer:** I compare each head with a single-task model and check whether the task gradients point in opposite directions. I can change the loss weights, give each task more private layers, or use a mixture of experts with one gate per task.

**The two-minute version:**

> I would share an encoder and predict order probability and delivery time with two heads. The final score is order probability minus lambda times predicted minutes. Lambda is a visible price for time, so we can tune it online without new training. The predictions must stay calibrated, or lambda loses its meaning. The alternative is a single joint ranking loss that contains the trade. It can optimize the final order more directly, but each change in the trade needs a new model and errors are harder to trace. I would launch the two-head version first and test the joint objective as a challenger.

### 10. Freshness and ad slots

**One breath:** Freshness is a controlled exploration bonus, and ads are a separate auction with quality rules. I add both after the main relevance score so that their cost is easy to measure.

**Math:** An exploration score for restaurant $r$ with $n_r$ impressions can be

$$
\tilde s_r = \hat s_r + c\sqrt{\frac{\log N}{n_r+1}}
$$

An ad with bid $b$ per click can be ranked by expected value,

$$
v_{ad}=b\,\hat p_{\text{click}}+\gamma\,\hat p_{\text{order}}
$$

**Intuition:** A new restaurant has no clicks because nobody has seen it, so the model can keep it hidden forever. A small bonus breaks that loop and shrinks as data arrives. An ad earns money now, but a poor ad can cost a future order.

**Next follow-up:** How do you find the true cost of ads?

**Answer:** I keep a long-running holdout with lower ad load. I compare orders per user, retention and total contribution between the groups. I also set a minimum relevance score and a maximum number of ads per page.

## Part D: Marketplace experiments

### 11. Switchback or A/B test

**One breath:** I use a user-level A/B test when users do not affect each other. I use a switchback when both arms share supply, because the arms would then affect each other.

**Math:** The usual A/B estimate assumes that $Y_i(z_1,\dots,z_n)=Y_i(z_i)$. This is part of SUTVA, the rule that one unit's outcome does not depend on another unit's treatment. The effect we want is

$$
\tau_{GATE}=E[Y(\text{everyone treated})]-E[Y(\text{no one treated})]
$$

**Intuition:** Suppose that treated customers get better dispatch and take the nearest dashers. Control customers then wait longer. The measured gap is larger than the gain from a full launch. A switchback gives the whole region one policy at a time, so both groups do not compete at the same moment.

**Next follow-up:** Give one example of each.

**Answer:** A new button color suits a user-level test. A dispatch rule or surge pricing suits a switchback. Restaurant ranking is in between, because it can move demand toward the same kitchens. I might start with a user-level test and check busy restaurants and dasher supply for interference.

**Second follow-up:** What else could you use?

**Answer:** I could randomize whole regions, which avoids carryover in time but gives few units. I could also use a synthetic control for one large region. Different treatment shares in different regions can measure the size of the interference.

### 12. Switchback design and analysis

**One breath:** I split time and regions into windows, assign each window at random, drop the start of each window when needed, and compute errors at the window level or higher.

**Math:** A regression for region $r$ and window $t$ is

$$
Y_{rt}=\alpha_r+\gamma_{h(t)}+\tau Z_{rt}+\varepsilon_{rt}
$$

Here $\gamma_{h(t)}$ covers the hour of the week. If $m$ orders in one window have correlation $\rho_c$, the variance grows by the design effect

$$
\mathrm{DEFF}=1+(m-1)\rho_c
$$

**Worked example:** With 200 orders per window and $\rho_c=0.05$, the design effect is 10.95. Treating the orders as independent would give a standard error that is about 3.3 times too small.

**Intuition:** Every order in a rainy Friday dinner window shares the same rain. A thousand orders in that window are closer to one observation than to a thousand.

**Next follow-up:** How long is a window?

**Answer:** The window should be much longer than the carryover, such as the time to finish active deliveries. Short windows give more units but more carryover bias. Long windows reduce that bias but give fewer units. I would try several lengths on past data in an A/A simulation. I drop a burn-in period after each switch and run for whole weeks.

**Second follow-up:** What can still go wrong?

**Answer:** Dashers can move between regions, so neighbors affect each other. Fixed alternation can line up with the daily cycle, so I randomize inside blocks of the same hour and weekday. With few regions, normal errors can be too optimistic, and I use a randomization test. A switchback also cannot measure slow effects such as retention.

### 13. Elasticity of supply and demand

**One breath:** Elasticity is the percent change in quantity for a one percent change in price. In a delivery marketplace, customers respond to fees and dashers respond to pay.

**Math:** With positive magnitudes,

$$
\epsilon_d=-\frac{\partial \ln Q_d}{\partial \ln P}, \qquad \epsilon_s=\frac{\partial \ln Q_s}{\partial \ln W}
$$

Suppose that demand jumps by a factor $k$, and that the fee and the pay move by the same percentage. The change that balances the market is

$$
\Delta \ln P=\frac{\ln k}{\epsilon_d+\epsilon_s}
$$

**Worked example:** Let demand rise 20 percent, with $\epsilon_d=1.0$ and $\epsilon_s=0.6$. Then $\Delta\ln P=0.182/1.6=0.114$, which is a rise of about 12 percent.

**Intuition:** If both sides react strongly, a small price change is enough. If dashers are slow to come online, the price must do more work or the wait grows.

**Next follow-up:** Can you estimate elasticity from past prices and orders?

**Answer:** A plain regression is biased, because prices rise when demand is already high. It can even suggest that higher fees cause more orders. I need randomized price changes or a good instrument. I also separate the quick response from the slow one, because dashers need time to go online.

**Second follow-up:** How does this affect an experiment?

**Answer:** A feature that raises demand can look excellent in a small test because supply has slack. At full launch the extra orders use up the dashers, waits grow and the gain shrinks. I test at high treatment shares and report results separately for hours with scarce supply.

### 14. Treatment effects by region

**One breath:** I expect different effects in dense and sparse regions. I plan the main splits in advance, test the interaction and shrink noisy regional estimates toward the average.

**Math:** With regional estimate $\hat\tau_r$, standard error $s_r$, overall mean $\mu$ and between-region variance $\omega^2$,

$$
\tilde\tau_r=B_r\hat\tau_r+(1-B_r)\mu, \qquad B_r=\frac{\omega^2}{\omega^2+s_r^2}
$$

**Worked example:** The overall effect is 1 point, $\omega=1$, and a small region shows 6 points with $s_r=2$. Then $B_r=0.2$, and the adjusted estimate is 2 points.

**Intuition:** The best result among 50 small regions is often luck. Shrinkage trusts a region only as much as its data allows.

**Next follow-up:** One region is worse and the average is better. Do you launch?

**Answer:** I check whether the interaction is real after correcting for many comparisons. I then look for a cause, such as low dasher density. If the harm repeats in a confirmation test, I launch by market type or hold back that region. I also report order-weighted and region-weighted averages, because large cities can hide a problem.

### 15. Novelty effects

**One breath:** A novelty effect is an early lift that fades as people get used to a change. I look at the effect by days since first exposure, not only by calendar day.

**Math:** For day $d$ since first exposure,

$$
\hat\tau(d)=\bar Y_T(d)-\bar Y_C(d), \qquad \hat\tau(d)\approx\tau_\infty+a\,e^{-d/\kappa}
$$

A positive $a$ suggests novelty. A negative $a$ suggests that people need time to learn, which is called a primacy effect.

**Intuition:** Regular users may click on a new carousel because it is different. New users have no old design to compare it with, so a lift only among regular users is a warning.

**Next follow-up:** The lift falls in week two. What do you check first?

**Answer:** I follow a fixed cohort, because the mix of users changes over time. I check for holidays, promotions and logging changes. The control arm must have the same cohort definition. If the decline is real, I run longer and decide on the stable level. A long-term holdout measures what remains after launch.

### 16. Guardrail metrics

**One breath:** Guardrails are metrics that must not get worse by more than an agreed margin while the primary metric improves.

**Math:** Let $\Delta$ be the change in a harmful metric such as the late rate, and let $m$ be the largest acceptable increase. A non-inferiority test uses

$$
H_0:\Delta\ge m \qquad H_1:\Delta<m
$$

The guardrail passes when the upper confidence bound for $\Delta$ is below $m$.

**Intuition:** "Not significant" does not mean "safe". A small test can miss serious harm, so the guardrail needs enough power too.

**Good marketplace guardrails:**

- **Customers:** cancellations, refunds, late deliveries and support contacts.
- **Dashers:** earnings per active hour, waiting time and declined offers.
- **Merchants:** preparation delays and the share of orders at small restaurants.
- **Systems:** p99 latency, error rate and fallback rate.
- **Experiment health:** sample ratio mismatch, which means that the traffic split differs from the plan.

**Next follow-up:** Conversion is up 1 percent and lateness has also risen. What do you do?

**Answer:** I compare the lateness interval with the margin that we set in advance. If it could exceed the margin, I do not launch as is. I look for the segment that causes the harm, raise the delivery-time weight and test again.

**Second follow-up:** The planned split is 50/50 and the counts are 50,600 and 49,400. Is that fine?

**Answer:** No. The chi-square statistic is 14.4 with one degree of freedom, and the p-value is about 0.00015. I stop reading the results and look for the cause in assignment, redirects, bot filters or lost logs.

## Part E: Offline wins that fail online

### 17. Why an offline win did not launch

**One breath:** I split the causes into five groups: the test, the data, the serving path, the metric and the marketplace. I check them in the order that is cheapest to rule out.

**Math:** The metric gap can be written as a sum of steps:

$$
\Delta_{off}-\Delta_{on}=(\Delta_{off}-\Delta_{replay})+(\Delta_{replay}-\Delta_{shadow})+(\Delta_{shadow}-\Delta_{on})
$$

Here replay scores later traffic with point-in-time data, and shadow scores live requests without showing the results. The first two gaps use the same offline metric. The last gap also contains a change of metric, so it needs a scale learned from past launches.

**Intuition:** Each step makes the test more like real life. The step where the gain disappears shows where the problem is.

**The order of checks:**

1. **Experiment:** I check the traffic split, the logging, the power and the actual exposure to the new model.
2. **Serving:** I compare live scores with offline scores for the same requests. I also check latency, timeouts and fallbacks.
3. **Data:** I look for leakage, an old test period and labels that arrived late.
4. **Metric:** I ask whether NDCG improved at positions that users see and for requests with real choices.
5. **Policy bias:** The old ranker created the training logs, so new choices have little data.
6. **Marketplace:** I check whether better ranking sent too many orders to the same kitchens.

**Next follow-up:** Offline NDCG rose 2 percent and conversion is flat. What is your first query?

**Answer:** I ask how often the top results changed between the two models for the same live request. If they rarely changed, the test had little to measure. If they changed a lot, I compare the logged features and scores with an offline recomputation.

### 18. Data leakage

**One breath:** Leakage happens when training uses information that will not exist at prediction time. The offline score is then too good.

**Math:** For a prediction at time $t$, every feature must be a function only of events already available at that time:

$$
x_t=f\left(\{e: \mathrm{available\_time}(e)\le t\}\right)
$$

Available time matters more than event time, because some events arrive late.

**Intuition:** Actual delivery time is a perfect clue that an order happened. It does not exist when the customer is still browsing.

**Common cases:**

- A 30-day restaurant conversion rate includes the order that we want to predict.
- A random split puts the same session in training and in test.
- A scaler or target encoder is fitted on all the data before the split.
- A later refund flag is joined to an earlier impression.

**Next follow-up:** How do you catch it?

**Answer:** I split by time, group sessions together and build features with point-in-time joins. I am suspicious of one feature with extreme importance or a sudden jump in AUC. I remove that feature and score again. I also delay features by one more day and see whether the gain collapses.

### 19. Training and serving skew

**One breath:** Skew means that the model receives different feature values in production than in training for the same situation. Drift is different, because there the world itself changes.

**Math:** For the same request, the mismatch rate of feature $j$ is

$$
\mathrm{mismatch}_j=\frac1n\sum_{i=1}^{n}\mathbf 1\left[\left|x^{serve}_{ij}-x^{train}_{ij}\right|>\epsilon_j\right]
$$

For drift between a reference share $e_b$ and a current share $a_b$ in each bin, a common score is

$$
\mathrm{PSI}=\sum_b (a_b-e_b)\ln\frac{a_b}{e_b}
$$

**Intuition:** Training may use a restaurant's preparation time from a clean nightly table. Serving may read a cache that is three hours old or a default of zero. The model is the same, but its input is not.

**Next follow-up:** How do you prevent it?

**Answer:** I log the features used at serving time and train on those logs when I can. Otherwise I use one shared definition for both paths. I compare a sample of live values with recomputed values each day. I also track missing values, defaults and feature age.

**Second follow-up:** The model was trained with only 10 percent of the negatives. What breaks?

**Answer:** The predicted probabilities are too high. With negative keep rate $w$ and model output $p$, the corrected value is

$$
q=\frac{p}{p+(1-p)/w}
$$

For $p=0.2$ and $w=0.1$, the true estimate is about 0.024. The order within one list is unchanged, but any score that mixes probability with minutes or money is wrong.

## Part F: ML in production

### 20. Observability

**One breath:** I monitor five layers: the service, the features, the predictions, the delayed labels and the business result. Each alert has an owner and an action.

**Math:** A useful calibration check for a group $g$ is

$$
\mathrm{calibration\ ratio}_g=\frac{\sum_{i\in g}\hat p_i}{\sum_{i\in g}y_i}
$$

A value near 1 is good. A value of 1.3 means that the model predicts 30 percent more orders than happened.

**Intuition:** A normal service returns an error when it breaks. A broken model still returns a number, so a dashboard of status codes looks healthy.

**What I log for each prediction:** request id, model version, feature values and age, score, position shown, fallback flag and latency. The later outcome is joined by request id.

**Next follow-up:** Orders arrive late, so how do you notice a problem quickly?

**Answer:** I use early signals that need no labels, such as score distribution, missing features, fallback rate and overlap with the previous model. I add clicks as a fast label and orders as the slower one. I compare with the same hour last week, because lunch and midnight differ.

### 21. Debugging a drop in production

**One breath:** I confirm that the drop is real, protect customers, find the time and segment where it began, and then follow the request from data to decision.

**Math:** A change in overall conversion splits into a mix part and a rate part. With segment share $s_g$ and rate $c_g$,

$$
\Delta C=\sum_g (s_g^1-s_g^0)\,c_g^0+\sum_g s_g^1\,(c_g^1-c_g^0)
$$

**Intuition:** Conversion can fall because more casual users arrived, even when every segment behaves as before. This split tells me whether the model or the traffic changed.

**Steps:**

1. I check whether logging or the metric definition changed.
2. I roll back or switch to the simple ranker if customers are being hurt.
3. I match the start time with model, feature, app and pricing releases.
4. I split by region, platform, model version and fallback flag.
5. I replay a few affected requests and compare features, scores and final order.
6. I fix the cause, add a test or alert for it, and write down what happened.

**Next follow-up:** All model metrics look normal, but conversion dropped in one region. What now?

**Answer:** I look outside the model. Dasher supply, a restaurant outage, a payment problem, weather or a competitor's promotion could explain it. A holdout on the old ranker is very useful here. If the holdout dropped too, the new model is probably not the cause.

**Second follow-up:** When do you retrain?

**Answer:** I retrain on a schedule when the data changes steadily, and earlier when a trigger such as poor calibration fires. The new model must beat the current one on recent data and pass a canary. Retraining on broken features would only teach the model the error.

## Part H: Three marketplace examples to keep ready

### 24. Dasher allocation

**One breath:** Dispatch is a matching problem. A model predicts the cost of each pair, and an optimizer chooses the set of assignments.

**Math:** With cost $c_{od}$ for order $o$ and dasher $d$,

$$
\min_x \sum_{o,d} c_{od}x_{od}\quad\text{s.t.}\quad \sum_d x_{od}=1,\ \ \sum_o x_{od}\le 1,\ \ x_{od}\in\{0,1\}
$$

This version assumes enough dashers and no batching.

**Intuition:** The nearest dasher for one order may be the only good choice for the next order. Solving a small batch together avoids that mistake.

**Next follow-up:** How do you evaluate a new cost model?

**Answer:** I check the ETA error and its tail offline, and replay past orders in a simulator. I then run a switchback by region and time. The primary metric could be delivery time, with dasher earnings and cancellations as guardrails.

### 25. Surge

**One breath:** Surge balances demand and supply for a short time in one area. It raises the fee, the dasher pay or both.

**Math:** Use the balance formula in section 13. A simple input is the ratio of open orders to available dashers, $u=D/S$.

**Intuition:** A fee reduces demand at once, while extra pay needs time to bring dashers. The two controls therefore work at different speeds.

**Next follow-up:** What can go wrong?

**Answer:** The price can swing up and down when the system reacts to its own effect. I smooth the signal, limit the step size and set a cap. I test with a switchback and watch fairness across neighborhoods.

### 26. Restaurant ranking

**One breath:** I rank by predicted order value for this user now, minus costs for delay and poor quality, with room for new restaurants.

**Math:** One score is

$$
s=\hat p_{\text{click}}\cdot\hat p_{\text{order}\mid\text{click}}\cdot \hat v-\lambda\,\hat t
$$

Here $\hat v$ is the expected contribution of an order, so $\lambda$ is in dollars per minute.

**Intuition:** A great restaurant 50 minutes away can be worse at noon on a workday than a good one nearby.

**Next follow-up:** Training the conversion head only on clicked items causes what problem?

**Answer:** It causes sample selection bias, because serving scores every shown item. One fix trains on all impressions with $P(\text{click and order})=P(\text{click})\,P(\text{order}\mid\text{click})$. The click head and the product both have labels on every impression.

## Rapid fire

1. **What is a p-value?** It is the chance of a result at least this extreme if the null hypothesis is true. It is not the chance that the null is true.
2. **What are type I and type II errors?** A type I error is a false alarm. A type II error misses a real effect.
3. **How does sample size change if the MDE is halved?** It becomes four times as large.
4. **How much variance does CUPED remove at a correlation of 0.7?** It removes 49 percent.
5. **What is an A/A test for?** It checks assignment, logging and the false positive rate when no real difference exists.
6. **What is sample ratio mismatch?** The observed split differs from the planned split by more than chance allows. The results are not safe to read until it is explained.
7. **You test 20 independent metrics at 5 percent and nothing is real. How likely is a false alarm?** It is about 64 percent, because $1-0.95^{20}\approx0.64$.
8. **How do you handle many metrics?** I choose one primary metric and correct the others with a method such as Holm or Benjamini-Hochberg.
9. **When is ROC AUC misleading?** It can look strong with very rare positives. I also check precision and recall.
10. **Does calibration change NDCG?** One strictly increasing correction for all items does not. A different correction per group can.
11. **What do pointwise, pairwise and listwise losses compare?** They look at one item, a pair of items, and the whole list.
12. **Why use the log discount in NDCG?** It gives less credit to lower positions, which users see less often.
13. **What is Simpson's paradox?** A trend inside every group can reverse in the total because the group sizes differ.
14. **What is carryover in a switchback?** The policy in one window affects results in the next one.
15. **Should a switchback error treat orders as independent?** No. It should cluster by window or by a larger unit.
16. **What is the difference between covariate shift and concept drift?** Covariate shift changes $P(x)$. Concept drift changes $P(y\mid x)$.
17. **What is a shadow deployment?** The new model scores live traffic, but users never see its output.
18. **What is a canary?** A small share of real traffic uses the new version while we watch for harm.
19. **What is point-in-time correctness?** Each training row uses only values that were available when the prediction was made.
20. **What does L2 regularization do?** It shrinks the weights and lowers variance at the cost of some bias.
21. **Why do gradient-boosted trees suit many tabular problems?** They handle mixed scales, thresholds and interactions with little preparation.
22. **What is a cold start?** A new user or restaurant has too little history. Content features, location averages and exploration help.
23. **Why is ETA often predicted as a quantile?** A late order hurts more than an early one. The pinball loss can target the 80th percentile, for example.
24. **When would you not use ML?** I would use a rule when it meets the goal, when labels are missing, or when an error is costly and hard to detect.
25. **Is a significant result always worth launching?** No. The lift must also cover its cost, and the guardrails must pass.

## Common mistakes in this round

- The answer gives a formula and never connects it to customers, dashers or merchants.
- The candidate proposes a user-level test for dispatch and does not mention shared supply.
- The candidate says "not significant" and means "no effect".
- The explanation of an offline and online gap stops at "distribution shift" and names no check.
- The candidate tunes lambda on predictions that are not calibrated.
- The candidate claims a launch or an online metric that the resume does not support.
