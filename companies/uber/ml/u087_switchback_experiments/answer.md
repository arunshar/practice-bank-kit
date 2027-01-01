# u087: Answer bank

Each concept has a one-breath answer, the math, an intuition and the next follow-up. Say the one-breath answer first and stop. Go deeper only when the interviewer asks.

**Notation:** $r$ is a region, $b$ is a time block, $Z_{rb}\in\{0,1\}$ is the assigned policy, $Y_{rb}$ is the block metric, $N$ is the number of region-blocks, $L$ is the block length, $c$ is the carryover time and $f=c/L$ is the share of a block that carryover touches.

**Numbers:** Every number comes from the practice scenario, from a worked example or from the small simulations in sections 6 and 16. Values from the source are marked. None of them is Uber data.

## The first 60 seconds

The reported round grades how fast and how exactly you define the metric. Say these three things first, and then stop for a reaction.

1. **Metric:** "My primary metric is completed rides per session. It is a ratio, so I will compute its interval as a ratio of sums."
2. **Decision rule:** "I ask one question. Does the change touch a resource that users share, such as drivers? If yes, I use a switchback by city and time of day. If no, I use a user-level A/B test."
3. **Choice:** "A change of the shown ETA changes who requests a ride, and requests compete for the same drivers. So I use a switchback here."

Define the metric in one breath: name the numerator, the denominator, the unit of time and place, and the rule for odd cases. For rides per session, the numerator is the completed rides that started from a session. The denominator is every session that loaded a price or an ETA. A session belongs to the block in which it started.

## The reported round, step by step

| Part | What I say |
|---|---|
| Metric | Completed rides per session, measured for each city and time block |
| Framework | A switchback, because the change touches shared drivers |
| Treatment | An ETA multiplier of 0.8, 1.0 and 1.2, where 1.0 is the control (source values) |
| Guardrails | Rider cancellations, driver earnings per online hour, and the gap between the shown and the real arrival time |
| Rollout | 1%, then 10%, then 50% of the region-blocks (source phases), with written rollback rules |
| Interval | 95%, for a ratio of sums, with whole blocks as the unit, by bootstrap or the delta method |
| Several metrics | One primary metric, and a correction for the secondary ones |
| Decision | Launch only when the interval of the primary metric is above zero and no guardrail fails |

Sections 15 to 19 explain the parts that the earlier sections do not cover: the grid and the rollout, the ratio interval, a result between 90% and 95%, several metrics, and the two common window lengths.

**Plan for 60 minutes:** Use 1 minute for the opening and 5 for the main answer. Then expect about 45 minutes of questions. Keep the last minutes for your own questions about the team's data systems. Good ones are "Who owns the assignment log?", "How late do trip outcomes arrive?" and "Which switchback analyses are automated today?"

**Two experiments to prepare:** Have both ready, so that you never search for an example.

| | ETA experiment | Product surface experiment |
|---|---|---|
| Change | The shown ETA is multiplied by 0.8, 1.0 or 1.2 | A new order of the shortcuts on the home screen |
| Metric | Completed rides per session | Sessions with a request per session |
| Shared resource | Yes, drivers | Nearly none, if the layout hardly changes total demand |
| Design | Switchback by city and time block | User-level A/B test |
| Cluster in the interval | Region-block or region-day | User, because one user has many sessions |
| Guardrail | Cancellations and the accuracy of the shown ETA | App latency and help contacts |
| Main risk | Riders lose trust when the shown time is too short | The novelty of the new layout wears off |

If the home screen change raised requests a lot, it would touch the driver supply too. I would then confirm the result with a switchback.

## The five-minute answer

1. **Need:** Riders share drivers, so a user-level split lets one arm take supply from the other. I want the effect of a full launch.
2. **Unit:** I randomize region-blocks. Each region is large enough to contain most of its own supply.
3. **Block length:** For a dispatch change I start near 4 hours and check it on past data. The block must be much longer than the carryover. For an effect that settles within about 5 minutes, windows of 30 to 60 minutes fit better, and section 19 compares the two.
4. **Washout:** I drop the first 30 to 60 minutes of each block from the analysis. The policy still runs during that time. With 30 minutes of carryover and coin flips, a 4-hour block loses 12.5 percent of the true effect without a washout. It loses none when the washout covers the carryover.
5. **Randomization:** I pair each region-block with the same hour and weekday in the next week. A coin decides which week gets treatment.
6. **Analysis:** I use one row per region-block, adjust for region and hour of the week, and cluster the errors. I confirm the result with a randomization test.
7. **Power:** With 1,680 blocks and 6 percent noise, the test can detect an effect of about 0.8 percent. I run whole weeks.
8. **Decision:** I fix the primary metric, guardrails, rollout phases and rollback rules before the start. I do not use this design for slow effects such as retention.

## 1. Interference and the estimand

**One breath:** A user-level A/B test assumes that my result does not depend on your policy. Riders in a marketplace compete for the same drivers, so that assumption fails and the estimate is biased.

**Math:** The usual assumption is $Y_i(z_1,\dots,z_n)=Y_i(z_i)$, which is part of SUTVA (the stable unit treatment value assumption). The quantity we want is the global average treatment effect:

$$
\tau = E[Y(\mathbf{1})]-E[Y(\mathbf{0})]
$$

Here $\mathbf{1}$ means that everyone is treated and $\mathbf{0}$ means that nobody is.

**Worked example:** A city has 1,000 riders and drivers for only 400 trips. A new feature raises the chance of a request from 0.50 to 0.55.

| World | Requests | Completed trips |
|---|---|---|
| Nobody treated | 500 | 400 |
| Everyone treated | 550 | 400 |
| 50/50 test, treated arm | 275 | $400\times 275/525\approx 209.5$ |
| 50/50 test, control arm | 250 | $400\times 250/525\approx 190.5$ |

The user-level test reports a lift of 10 percent. The true effect of a launch on completed trips is zero.

**Intuition:** The treated riders took trips away from the control riders. The test counts each such trip twice, once as a gain and once as a loss.

**Next follow-up:** Is the user-level estimate always too large?

**Answer:** No. Competition for a shared resource usually inflates it. Positive spillover can shrink it. For example, a rule that frees drivers sooner also helps control riders, so the gap between the arms looks too small.

## 2. What a switchback is

**One breath:** A switchback randomizes a whole region for a block of time and then draws a policy again for the next block. Everyone who shares supply at that moment sees the same policy.

**Math:** The simple estimator is the difference in block means:

$$
\hat\tau = \frac{1}{N_1}\sum_{Z_{rb}=1}Y_{rb}-\frac{1}{N_0}\sum_{Z_{rb}=0}Y_{rb}
$$

It is unbiased for $\tau$ when a fixed number of blocks is treated at random and two conditions hold. Regions do not affect each other, and a block's outcome depends only on its own policy.

**Intuition:** The city serves as its own control. We compare the city with itself at different times, and a coin chooses the times.

**Next follow-up:** Which assumption did you trade for which?

**Answer:** I removed interference between users who share a region and time. In exchange, I must now handle interference over time, which is carryover. I also lose sample size, because the unit is a block and no longer a user.

## 3. Choosing the region

**One breath:** The region should contain most of its own supply and demand. Larger regions leak less, but they give fewer units.

**Math:** Build a graph in which nodes are small map cells and edge weights $w_{uv}$ count driver moves or trips between cells. For a partition into regions, the leakage is

$$
\text{leakage}=\frac{\sum_{(u,v)\ \text{in different regions}}w_{uv}}{\sum_{(u,v)}w_{uv}}
$$

Choose the smallest regions whose leakage stays under a limit that you set in advance.

**Intuition:** If drivers cross a border every few minutes, the two sides are one market. They must then share one policy.

**Next follow-up:** Two neighboring zones still exchange drivers. What do you do?

**Answer:** I first merge them or randomize the whole city. If I need more units, I keep a buffer strip between zones and leave it out of the analysis. I can also compare a zone's result when its neighbors have the same policy and when they have the other one. A large gap shows spillover.

## 4. Block length

**One breath:** Short blocks give more units but more carryover bias. Long blocks reduce that bias but give fewer units. I pick the length that has the smallest total error on past data.

**Math:** Let $T$ be the total number of region-hours, so $N=T/L$. With no washout and independent fair assignment, the error is roughly

$$
\mathrm{MSE}(L)\approx\left(\tau\,\frac{c}{L}\right)^2+\frac{4\sigma_L^2 L}{T}
$$

Here $\sigma_L^2$ is the variance of one block mean after adjustment.

**Worked example:** Take $T=20\times 14\times 24=6{,}720$ region-hours, $c=0.5$ hours, a true effect of 2 percent and $\sigma_L=6$ percent for every length. The values below are percentage points.

| Block length | Blocks | Bias | Standard error | Root of MSE |
|---|---|---|---|---|
| 1 hour | 6,720 | 1.00 | 0.15 | 1.01 |
| 2 hours | 3,360 | 0.50 | 0.21 | 0.54 |
| 4 hours | 1,680 | 0.25 | 0.29 | 0.38 |
| 8 hours | 840 | 0.13 | 0.41 | 0.43 |
| 12 hours | 560 | 0.08 | 0.51 | 0.51 |

Four hours is the best row here. In practice $\sigma_L$ changes with $L$, so I measure it for each length.

**Intuition:** Each switch costs a fixed amount of mixed time. Longer blocks spread that cost over more clean time.

**Next follow-up:** How do you choose the length from real data?

**Answer:** I take several weeks with no experiment and assign fake policies for each candidate length. This is an A/A simulation, and it gives $\sigma_L$ and the false positive rate. I estimate carryover from trip length, driver idle time, or a simulator. I then add a known effect with that carryover and pick the length with the smallest error.

## 5. Carryover and washout

**One breath:** Carryover means that the last policy still affects the start of the next block. Drivers are already in certain places and trips are still in progress. I drop the start of each block, which is called a washout or burn-in.

**Math:** Suppose that the old policy stays in full effect for the first share $f=c/L$ of a block. Treated blocks average $(1-f)\tau+f\tau E[Z_{b-1}]$ above the baseline, and control blocks average $f\tau E[Z_{b-1}]$. The result depends on how the previous block was chosen:

$$
E[\hat\tau]=(1-f)\,\tau\quad\text{(independent coin flips)}
$$

$$
E[\hat\tau]=(1-2f)\,\tau\quad\text{(strict alternation)}
$$

With $L=4$ hours and $c=1$ hour, $f=0.25$. Independent flips keep 75 percent of the effect, and alternation keeps 50 percent.

**Intuition:** Under alternation the previous block always had the other policy, so every start is contaminated. Under coin flips the previous block had the same policy half of the time.

**Next follow-up:** Do you drop the data or model the carryover?

**Answer:** I drop it by default, because that needs only an upper limit on $c$. The cost is some data: a 30-minute washout in a 4-hour block removes 12.5 percent of the time. A model adds the previous policy to the regression:

$$
Y_{rb}=\alpha_r+\gamma_{h(b)}+\tau_0 Z_{rb}+\tau_1 Z_{r,b-1}+\varepsilon_{rb}
$$

The full-launch effect is then $\tau_0+\tau_1$. This keeps all the data, but it assumes that carryover lasts one block and adds up. I use $\tau_1$ mostly as a check. After a good washout it should be near zero.

**Second follow-up:** Does the washout remove all bias?

**Answer:** It does so only if carryover ends within the washout. Effects such as driver fatigue or a daily earnings goal can last until the next day. I would then use day-long blocks or randomize whole cities.

## 6. Randomization

**One breath:** I randomize inside matched groups, so both policies see the same hours, weekdays and regions. I do not alternate on a fixed schedule.

**Math:** Pair block $b$ in week 1 with the same hour and weekday in week 2. Draw $Z_{rb}\sim\mathrm{Bernoulli}(1/2)$ and set the partner to $1-Z_{rb}$. The estimator is the mean of the $n=N/2$ pair differences $D_j$, each taken as treatment minus control:

$$
\hat\tau=\frac1n\sum_{j=1}^{n}D_j,\qquad \widehat{\mathrm{SE}}=\frac{s_D}{\sqrt n}
$$

This standard error treats the pairs as independent, so I also check it with clustering or a randomization test.

| Scheme | Strength | Weakness |
|---|---|---|
| Strict alternation | It is simple and always balanced. | It has the most carryover bias and can match a daily cycle. |
| Independent coin flips | It supports clean inference and has less carryover bias. | It can be unbalanced by chance in a short test. |
| Matched pairs or strata | It removes the hour and weekday pattern. | It needs an even number of weeks. |

**Intuition:** Friday evening differs from Tuesday morning far more than the new policy differs from the old one. The design should compare Friday evening with Friday evening.

**Next follow-up:** Why exactly is alternation risky?

**Answer:** With 12-hour blocks, alternation gives treatment every day block and control every night block. The policy and the time of day are then the same variable in that city. With 4-hour blocks there are 6 blocks a day, so within a city the same hours get the same policy every day. Alternation also has the largest carryover bias, as section 5 shows.

**Simulation check:** The script below uses 20 regions, 14 days, 4-hour blocks, 1 hour of carryover and noise with an hourly correlation of 0.9. With seed 0 and 1,000 runs per line, it gave these results.

| Quantity | Result | Expected |
|---|---|---|
| False positives, hourly rows treated as independent | 29.0 percent | 5 percent |
| False positives, one row per block | 4.7 percent | 5 percent |
| Average estimate of a true effect of 1, coin flips | 0.753 | 0.75 |
| Average estimate, strict alternation | 0.506 | 0.50 |
| Average estimate, coin flips with a 1-hour washout | 1.000 | 1.00 |

```python
import random, statistics as st
from math import sqrt

def run(rng, alternate=False, burn=0, tau=0.0, R=20, H=336, L=4, c=1, rho=0.9):
    """One switchback: R regions, H hours, L-hour blocks, c hours of carryover."""
    cells, blocks = {0: [], 1: []}, {0: [], 1: []}
    for _ in range(R):
        z = [rng.randint(0, 1) for _ in range(H // L)]
        if alternate:
            z = [(z[0] + k) % 2 for k in range(H // L)]
        e = rng.gauss(0, 1)
        for k, zk in enumerate(z):
            ys = []
            for h in range(L):
                active = z[k - 1] if (h < c and k > 0) else zk
                if h >= burn:
                    ys.append(tau * active + e)
                e = rho * e + sqrt(1 - rho**2) * rng.gauss(0, 1)
            cells[zk] += ys
            blocks[zk].append(st.fmean(ys))
    def diff_and_z(g):
        d = st.fmean(g[1]) - st.fmean(g[0])
        return d, d / sqrt(st.variance(g[1]) / len(g[1]) + st.variance(g[0]) / len(g[0]))
    return diff_and_z(cells), diff_and_z(blocks)

rng = random.Random(0)
null = [run(rng) for _ in range(1000)]
print("false positives, hourly rows:", st.fmean(abs(c[1]) > 1.96 for c, _ in null))
print("false positives, block means:", st.fmean(abs(b[1]) > 1.96 for _, b in null))
for name, kw in [("random", {}), ("alternating", {"alternate": True}), ("random, 1h burn-in", {"burn": 1})]:
    print(name, round(st.fmean(run(rng, tau=1.0, **kw)[1][0] for _ in range(1000)), 3))
```

## 7. Clustered variance

**One breath:** The policy is assigned to a block, so the block is the unit of analysis. Thousands of trips in one block share the same weather and traffic, and they do not count as thousands of independent results.

**Math:** If $m$ trips in a block have correlation $\rho_c$, the variance grows by the design effect:

$$
\mathrm{DEFF}=1+(m-1)\rho_c
$$

With $m=500$ and $\rho_c=0.02$, the design effect is about 11. The trip-level standard error is then about 3.3 times too small. The cluster-robust variance for a regression with rows $X$ and residuals $\hat u$ is

$$
\widehat{V}=(X^\top X)^{-1}\left(\sum_{g}X_g^\top\hat u_g\hat u_g^\top X_g\right)(X^\top X)^{-1}
$$

Here $g$ is a cluster.

**Intuition:** A concert that ends at 10 p.m. moves every trip in that block together. The block tells us about one evening, not about 500 separate ones.

**Next follow-up:** Do you cluster by block, by region-day or by region?

**Answer:** The block is the minimum, because assignment happens there. With independent coin flips and no carryover, block-level errors are valid under a common effect, even when the noise is correlated over time. Carryover, paired assignment or effects that vary by region can break this. I then cluster by region-day or region. Clustering by region needs many regions, and about 40 is a common rule of thumb.

**Second follow-up:** You have 5 regions. What now?

**Answer:** I use a randomization test, covered next. It relies on the assignment that I made, and it does not need many clusters.

## 8. Randomization test

**One breath:** I assume that the policy has no effect at all. I then redraw the assignment many times with the same rules, and I count how often the fake effect is as large as the real one.

**Math:** For $M$ redrawn assignments with estimates $\hat\tau^{(k)}$,

$$
p=\frac{1+\sum_{k=1}^{M}\mathbf{1}\{|\hat\tau^{(k)}|\ge|\hat\tau|\}}{1+M}
$$

**Intuition:** If the policy does nothing, then the labels are arbitrary. The real labels should not look special next to other labels that the coin could have produced.

**Next follow-up:** What exactly does it test, and how do you get an interval?

**Answer:** It tests the sharp null, which says that no block's outcome would change under any assignment. That null also rules out carryover. For an interval, I subtract a candidate effect $\tau_0$ from the treated blocks and test again. The interval holds every $\tau_0$ that the test does not reject. This step assumes the same effect in every block.

## 9. Power and test length

**One breath:** The sample size is the number of region-blocks, and the noise is the spread between block means. I solve for the smallest effect that I can detect, and I round the length up to whole weeks.

**Math:** With half of the $N$ blocks in each arm,

$$
\mathrm{SE}(\hat\tau)=\frac{2\sigma_L}{\sqrt N},\qquad
\mathrm{MDE}=(1.96+0.84)\,\frac{2\sigma_L}{\sqrt N},\qquad
N=\frac{4(1.96+0.84)^2\sigma_L^2}{\delta^2}
$$

**Worked example:** With $\sigma_L=6$ percent and $N=1{,}680$, the MDE is $2.8\times 12/\sqrt{1680}\approx 0.82$ percent. To detect 0.5 percent, the test needs about $31.4\times 36/0.25\approx 4{,}520$ blocks. At 120 blocks a day, that is about 38 days, so I plan 6 weeks.

**Why more trips do not help much:** The block variance has two parts:

$$
\sigma_L^2=\sigma_{\text{between}}^2+\frac{\sigma_{\text{trip}}^2}{m}
$$

More trips per block shrink only the second part. More blocks shrink both.

**Intuition:** A larger city makes each block mean cleaner, but it does not create more evenings.

**Next follow-up:** Six weeks is too long. How do you shorten the test?

**Answer:** I use these steps in order:

1. **Reduce variance:** Adjust for the region, the hour of the week and earlier data (section 10).
2. **Change the metric:** Use a less noisy metric that responds faster, such as pickup time or the completion rate.
3. **Add regions:** Include more cities if the policy can run there.
4. **Shorten blocks:** Do this only if the measured carryover allows it.
5. **Accept a larger MDE:** This is fine if a smaller effect would not change the launch decision.

I do not stop at the first significant day. If early stopping is needed, I plan a sequential test from the start.

## 10. Variance reduction

**One breath:** Most of the noise comes from known patterns, such as the hour, the weekday and the city. I remove these patterns with fixed effects and with data from before the test.

**Math:** The main regression has one row per region-block:

$$
Y_{rb}=\alpha_r+\gamma_{h(b)}+\theta X_{rb}+\tau Z_{rb}+\varepsilon_{rb}
$$

Here $X_{rb}$ is the average of the same region and hour of the week in the weeks before the test. This is the CUPED idea at block level. If $X$ has correlation $\rho_x$ with the remaining noise, the variance falls by the factor $1-\rho_x^2$. With $\rho_x=0.5$, the MDE in section 9 falls from 0.82 to about 0.71 percent.

**Intuition:** We already know that Friday evening is busy. Subtracting what we know leaves a smaller surprise, and the policy effect is easier to see.

**Next follow-up:** Which covariates are unsafe?

**Answer:** Any variable that the policy can change is unsafe. The number of open drivers during the block is one example, because a dispatch rule changes it. Weather is safe. Data from before the experiment is also safe.

## 11. Metrics and weighting

**One breath:** I choose one primary metric at the market level, a few guardrails, and a fixed rule for weighting blocks. Many marketplace metrics are ratios, so the weighting changes the question.

**Math:** For a ratio such as completed trips $C$ over requests $Q$, two estimates are possible for each arm. Here the sums and $N$ cover only the blocks of that arm:

$$
\text{block-weighted}=\frac1N\sum_b\frac{C_b}{Q_b},\qquad
\text{request-weighted}=\frac{\sum_b C_b}{\sum_b Q_b}
$$

The second one is a ratio of sums, so its error uses the delta method over clusters. With $\hat R=\sum_b C_b/\sum_b Q_b$, the linear form is

$$
\widehat{\mathrm{Var}}(\hat R)\approx\frac{1}{(\sum_b Q_b)^2}\sum_b (C_b-\hat R\,Q_b)^2
$$

**Intuition:** A quiet block at 4 a.m. and a busy block at 6 p.m. count the same in the first estimate. The second estimate counts each request the same, so it follows the business result more closely.

**Next follow-up:** What is your guardrail metric?

**Answer:** I name one at once: rider cancellations after a match, because they rise quickly when riders are disappointed. For a dispatch change I also watch the 95th percentile of pickup time, driver earnings per online hour, driver idle time and system latency. I also check that no city or neighborhood is much worse off. The policy can change the number of requests, so I report total trips along with the ratio.

## 12. When to use a switchback

**One breath:** I use it when users share supply, the effect appears quickly, and the platform can switch a whole region cleanly. I avoid it when the effect is slow, when users would notice the changes, or when users do not affect each other.

**Math:** The choice compares total error across designs:

$$
\mathrm{MSE}=\text{bias}^2+\text{variance}
$$

A user-level test has low variance and high interference bias. A switchback has moderate variance and some carryover bias. A test that randomizes cities has neither kind of bias when the cities are isolated, but it has high variance.

| Situation | Design | Reason |
|---|---|---|
| Button color or help text | user-level A/B test | Users do not affect each other. |
| Dispatch, matching or batching | switchback | Users share drivers, and effects appear in minutes. |
| Surge pricing | switchback with care | Users share drivers, but riders may see prices change. |
| Driver incentive over a month | city-level test | The effect is slow and carries over for weeks. |
| Launch in one large city | synthetic control or a switchback in that city | There is no second similar unit. |
| Loyalty program | long user-level holdout or city-level test | Retention needs months. |

**Intuition:** Each design chooses where to put a wall between treatment and control. The wall should stand where few effects cross it.

**Next follow-up:** The user-level test shows +3 percent and the switchback shows +0.5 percent. Which one do you trust?

**Answer:** I trust the switchback more for the launch decision, if its checks pass. The gap is what competition for shared drivers would cause. I first confirm that both tests use the same metric, population and weeks. I then compare the intervals, because a noisy switchback may still include 3 percent. I also check that a short block has not hidden part of the effect through carryover.

## 13. Validity checks and launch

**One breath:** Before I read the effect, I check that the right policy ran at the right time and that the arms were comparable. I then read the primary metric, the guardrails and the carryover check, in that order.

**Math:** With $N$ blocks assigned by independent fair coin flips, the treated count has mean $N/2$ and standard deviation $\sqrt N/2$. For $N=1{,}680$, a count outside about $840\pm 40$ needs an explanation. A matched design should be balanced exactly.

**Checks before reading the result:**

1. **Assignment:** The logged policy matches the planned policy in nearly every block.
2. **A/A test:** Fake assignments on past data give about 5 percent false positives.
3. **Placebo:** The assignment has no effect on the metric in the weeks before the test.
4. **Balance:** Weather, holidays and large events are similar in both arms.
5. **Carryover:** The estimate stays stable when the washout grows from 30 to 60 minutes.
6. **Trips across a switch:** Each trip keeps the policy from its request time.

**Intuition:** An assignment error can look exactly like a policy effect. These checks cost little, and they must come before anyone sees the result.

**Next follow-up:** The result is positive and significant. What do you do next?

**Answer:** I look at the interval, the guardrails and the main regions. I then launch in stages and keep a few cities on the old policy for some months. This holdout measures slow effects that the switchback could not see, such as driver retention.

## 14. The flawed test

**One breath:** The teammate alternated the policy every hour and computed the error over trips. The effect is probably biased, and the error is far too small.

**Math:** With $L=1$ hour and $c=0.5$ hours, $f=0.5$. Strict alternation then gives $E[\hat\tau]=(1-2f)\tau=0$, so the test can miss a real effect completely.

**Intuition:** Half of each hour still runs under the other policy, so the two arms average to the same mixture.

**Next follow-up:** Can you rescue the data?

**Answer:** I can rescue part of it. I drop the first 30 minutes of each hour, collapse the rest to one row per block, and compute clustered errors. The time of day is still a problem, because 24 is even and each hour of the day always has the same policy within a city. If every city used the same schedule, the hour and the policy are the same variable and no adjustment helps. If cities started on different policies, I can compare cities at the same hour, but only a few cities carry that information. I would run the test again with matched random blocks.

## 15. Treatment grid and rollout

**One breath:** A continuous treatment needs a few fixed values, a control in the middle and limits that protect users. I raise the share of treated blocks in steps, and each step has a written rule that stops it.

**Math:** With three arms, $N=1{,}680$ blocks give 560 blocks for each arm. The standard error of one comparison with the control is

$$
\mathrm{SE}=\sigma_L\sqrt{\frac{1}{560}+\frac{1}{560}}=6\times 0.0598\approx 0.36\text{ percent}
$$

The smallest effect that the test can detect is then about $2.8\times 0.36\approx 1.0$ percent, compared with 0.82 percent for two arms.

**Grid:** The source uses an ETA multiplier of 0.8, 1.0 and 1.2. Three points show the direction of the effect and whether it bends. I can also fit one slope over all arms, which uses all blocks but assumes a straight line. I keep the range small, because a multiplier of 0.8 shows riders a time that is 20 percent too short. The gap between the shown and the real arrival time is therefore a guardrail. I would also ask the product and legal teams before the app shows an estimate that we know is wrong.

**Rollout:** The phases 1%, 10% and 50% come from the source. In a switchback I read them as the share of region-blocks that get the treatment.

| Phase | Purpose | What I read | Error compared with 50% |
|---|---|---|---|
| 1% | Find crashes and wrong assignments | Logs, latency, error rate | about 5.0 times larger |
| 10% | Find strong harm | Guardrails | about 1.7 times larger |
| 50% | Measure the effect | The primary metric | 1 |

The last column follows from $\mathrm{Var}\propto 1/p+1/(1-p)$ for a treated share $p$. The first two phases are safety checks, and they cannot measure a small effect. Each phase covers at least one full day with its peaks.

**Rollback triggers:** I write them before the start.

- A guardrail interval lies fully on the bad side of its limit, for example cancellations up by more than 2 percent.
- A system metric fails, such as the crash rate or dispatch latency. This trigger is automatic and needs no statistics.
- The logged policy differs from the plan in more than 1 percent of the blocks.

**Intuition:** Small phases answer "is it safe?" Only the equal split answers "does it work?"

**Next follow-up:** Can you add the data of the three phases together?

**Answer:** I do not simply pool them. The treated share changes with the date, so a busy later week would hold more treated blocks and would look like an effect. I report the 50% phase alone, or I estimate the effect inside each phase and then combine the estimates.

## 16. Interval for a ratio metric

**One breath:** Rides per session is a ratio of two random sums, and sessions in one block are related. I treat each block as one pair of numbers, and I compute the interval with the delta method or by drawing whole blocks again.

**Math:** An arm has $n$ blocks with rides $C_b$ and sessions $Q_b$. The ratio is $\hat R=\sum_b C_b/\sum_b Q_b$, and the delta method gives

$$
\widehat{\mathrm{SE}}(\hat R)=\frac{1}{\sum_b Q_b}\sqrt{\frac{n}{n-1}\sum_b (C_b-\hat R\,Q_b)^2}
$$

This is the formula of section 11 with a small-sample factor.

**Worked example on paper:** Each arm has four blocks, written as (rides, sessions).

| Arm | Blocks | Ratio | Residuals $C_b-\hat R Q_b$ | Standard error |
|---|---|---|---|---|
| Treatment | (30,100), (60,150), (12,80), (24,120) | 126/450 = 0.280 | 2, 18, -10.4, -9.6 | 0.059 |
| Control | (25,100), (40,160), (15,90), (20,100) | 100/450 = 0.222 | 2.8, 4.4, -5.0, -2.2 | 0.019 |

1. The squared residuals of the treatment arm add up to $4+324+108.16+92.16=528.32$.
2. Multiply by $4/3$, take the root and divide by 450 sessions. The result is $26.54/450=0.059$.
3. The difference is $0.280-0.222=0.058$.
4. Its standard error is $\sqrt{0.059^2+0.019^2}=0.062$.
5. The 95% interval is $0.058\pm 1.96\times 0.062$, or about $-0.064$ to $0.179$. It contains zero, so four blocks per arm prove nothing.

A binomial formula over the 450 sessions of the treatment arm gives a standard error of 0.021. That is 2.8 times too small, because sessions in one block move together.

**Bootstrap:** Draw the blocks of each arm with replacement, compute the two ratios again, and keep the difference. Repeat this many times. The 2.5% and 97.5% points are the interval. Draw whole blocks, or whole region-days when neighboring blocks are related. With a matched design, draw whole pairs.

**Which one to quote:** The source prefers the bootstrap for a switchback ratio. It needs no formula, and it also works for a percentile. The delta method is fast and exact enough when there are many blocks. I ran both on simulated blocks with no true effect and counted how often the 95% interval contained zero.

| Blocks in each arm | Runs | Delta method | Bootstrap | Binomial formula over sessions |
|---|---|---|---|---|
| 5 | 1,000 | 90.3 percent | 88.8 percent | 68.8 percent |
| 60 | 600 | 95.3 percent | 94.2 percent | 65.3 percent |

Both methods are close to 95 percent with 60 blocks. With 5 blocks both intervals are too narrow, so the bootstrap does not fix a small number of units. I would then use the randomization test of section 8.

```python
from math import sqrt

def ratio_and_se(blocks):
    """blocks holds one (rides, sessions) pair per block. Return the ratio and its delta-method SE."""
    n = len(blocks)
    sessions = sum(q for _, q in blocks)
    r = sum(c for c, _ in blocks) / sessions
    spread = sum((c - r * q) ** 2 for c, q in blocks) * n / (n - 1)
    return r, sqrt(spread) / sessions

def delta_interval(treated, control, z=1.96):
    (r1, s1), (r0, s0) = ratio_and_se(treated), ratio_and_se(control)
    half = z * sqrt(s1 ** 2 + s0 ** 2)
    return r1 - r0 - half, r1 - r0 + half

def bootstrap_interval(treated, control, rng, runs=400):
    """Percentile interval. Whole blocks are drawn with replacement inside each arm."""
    def ratio(blocks):
        drawn = rng.choices(blocks, k=len(blocks))
        return sum(c for c, _ in drawn) / sum(q for _, q in drawn)
    diffs = sorted(ratio(treated) - ratio(control) for _ in range(runs))
    return diffs[int(0.025 * runs)], diffs[int(0.975 * runs) - 1]
```

In the simulation, a block had 50 to 400 sessions, and its true conversion rate came from a normal distribution with mean 0.30 and deviation 0.05. The random seed was 0.

**Intuition:** The interval must answer "what if we had drawn other evenings?" It must not answer "what if other riders had opened the app on the same evenings?"

**Next follow-up:** What does a 95% interval mean?

**Answer:** If I repeated the whole experiment many times, about 95 percent of the intervals built this way would contain the true effect. It does not say that this one interval contains it with 95 percent probability. For the decision, I read both ends. I ask whether the lower end is above zero, and whether the upper end is large enough to matter.

## 17. An effect at 90 percent but not at 95 percent

**One breath:** The rule was 95 percent, so the test did not reach it. I report the estimate and the interval, I check the power, and I do not change the level after seeing the data.

**Worked example:** One week has $20\times 7\times 6=840$ blocks. The standard error is $12/\sqrt{840}=0.41$ percent, and the estimate is 0.72 percent.

| Quantity | Value |
|---|---|
| z value and p-value | 1.74 and 0.082 |
| 90% interval | 0.04 to 1.40 percent |
| 95% interval | -0.09 to 1.53 percent |
| Power if the true effect is 0.72 percent | 41 percent |
| Blocks for 80 percent power | $(2.8\times 12/0.72)^2\approx 2{,}180$, or about 18 days |

**What I say:**

1. **Result:** The data fits a small positive effect, and it also fits zero. It is not evidence that the change does nothing.
2. **Power:** The test was too small for an effect of this size. The size of the observed effect is also likely to be too high, because small tests reach such values mostly by luck.
3. **Multiple testing:** I ask how many metrics, arms and segments we looked at. If this is the best of five, the evidence is weaker still.
4. **Next step:** I run a new test that is planned for 80 percent power, here 3 full weeks. I can also reduce the noise first (section 10).
5. **Decision under uncertainty:** If the change is cheap, easy to undo and safe on all guardrails, a product owner may launch it with a holdout. That is a business choice, and I would not call the effect proven.

**Intuition:** The line at 95 percent is a promise about how often we fool ourselves. Moving the line after the result breaks the promise.

**Next follow-up:** Can you run the same test one more week?

**Answer:** I can do it only if the plan allowed a second look. Each extra look gives chance another try, so a sequential plan must set a stricter level from the start. Otherwise I start a new test.

## 18. Several metrics or arms

**One breath:** Each extra test is another chance for a false alarm. I name one primary metric, and I correct the rest.

**Math:** With $m$ independent tests at 5 percent and no real effect, the chance of at least one false alarm is $1-0.95^m$. For $m=5$ it is 22.6 percent.

| Method | Rule | When I use it |
|---|---|---|
| Bonferroni | Test each at $0.05/m$ | Few tests, and any false alarm is costly |
| Holm | Sort the p-values and test them at $0.05/m$, $0.05/(m-1)$ and so on, until one fails | The same guarantee with more power |
| Benjamini-Hochberg | Find the largest $k$ with $p_{(k)}\le 0.05\,k/m$, and call the $k$ smallest p-values significant | Many exploratory metrics, where some false alarms are fine |

- **Primary metric:** One metric with one comparison needs no correction.
- **Two treatment arms against one control:** That is two comparisons. With 2.5 percent each, the smallest detectable effect of section 15 grows from about 1.0 to 1.1 percent.
- **Guardrails:** I do not make them stricter. A correction would make it harder to notice harm.
- **Segments:** Results by city or rider type are ideas for the next test.

**Intuition:** If you throw five darts with your eyes closed, one of them may hit the board. That does not show skill.

**Next follow-up:** The primary metric is flat and a secondary one is significant after the correction. Do you launch?

**Answer:** I do not launch on that alone. I report it, and I make it the primary metric of a new test.

## 19. Minutes or hours: two window defaults

**One breath:** The window must be long compared with the carryover. An effect that settles in minutes allows windows of 30 to 60 minutes. An effect that moves drivers around the city needs hours.

**Math:** Drop $w$ minutes at each end of a window of length $L$, and let the old policy last $c$ minutes. With coin flips, the share of the effect that is lost is

$$
f'=\frac{\max(0,\,c-w)}{L-2w}\qquad\text{for } c\le L-w
$$

| Window | Dropped | Carryover $c$ | Data kept | Effect lost | Blocks in 14 days and 20 cities |
|---|---|---|---|---|---|
| 30 min | 5 min at each end | 5 min | 67 percent | none | 13,440 |
| 60 min | 5 min at each end | 5 min | 83 percent | none | 6,720 |
| 60 min | 5 min at each end | 30 min | 83 percent | 50 percent | 6,720 |
| 4 hours | first 30 min | 30 min | 87.5 percent | none | 1,680 |

**When each one fits:** The source calls windows of 30 to 60 minutes with 5 minutes dropped on each side a common default. It fits when the effect acts inside one session, such as a shown ETA or a price that changes the decision to request. The practice scenario here is a dispatch rule. It changes where drivers are, and that takes about 30 minutes to fade, so I start near 4 hours.

**Why drop the end too:** A ride that is requested in the last minutes runs mostly under the next policy. Dropping these requests keeps the outcome and the policy together.

**Intuition:** Short windows give many more coin flips, but only if the market forgets the last policy quickly.

**Next follow-up:** You do not know the carryover. What do you choose?

**Answer:** I take the longer window first, because a biased result is worse than a slow one. I then read the metric minute by minute after each switch. If it is flat after 5 minutes, the next test can use 60-minute windows.

## 20. Rapid fire

1. **What is the unit of randomization?** It is one region during one time block.
2. **Which assumption does a user-level test break in a marketplace?** It breaks the part of SUTVA that says users do not affect each other.
3. **What is the estimand?** It is the outcome when everyone is treated minus the outcome when nobody is.
4. **What is carryover?** The policy of one block still affects the outcome of a later block.
5. **What is a washout?** It is the time after a switch that the analysis drops.
6. **Which policy runs during the washout?** The new block's policy runs, so the market can settle under it.
7. **Does carryover usually shrink or inflate the estimate?** It shrinks it in the simple model, because each arm contains some of the other policy.
8. **Why does alternation double that bias?** The previous block always has the other policy. With coin flips this happens half of the time.
9. **What happens to the standard error if you double the number of blocks?** It falls by a factor of about 1.41, if the noise per block stays the same.
10. **What happens if you double the trips per block?** Only the trip-level part of the noise falls, so the gain is often small.
11. **Why run whole weeks?** Weekdays and weekends differ, and partial weeks unbalance them.
12. **Which policy does a trip get when it crosses a switch?** It keeps the policy from its request time.
13. **What do you do with only a few regions?** Use a randomization test in place of large-sample clustered errors.
14. **What is an A/A simulation for?** It checks the false positive rate and measures the noise for each block length.
15. **Can you control for open drivers during the block?** No. The policy can change that number.
16. **Can a switchback measure retention?** No. Each user sees both policies within days.
17. **How do you detect spillover between zones?** Compare zones whose neighbors share their policy with zones whose neighbors do not.
18. **How do two switchbacks run in the same cities?** Randomize them independently, or run them at different times if they may interact.
19. **What is the difference between a switchback and a crossover trial?** The idea is the same. A crossover trial switches patients, and a switchback switches markets many times.
20. **When is difference-in-differences better?** It helps when the launch dates are already fixed and nobody can randomize. It needs parallel trends.
21. **How do you handle a holiday or a system outage?** Set the exclusion rule in advance, and drop the matched partner block too.
22. **Should you report a relative effect?** Yes, next to the absolute one. Use the control mean as the base, and use the delta method for its error.
23. **What do you say in the first sentence?** I name a ratio metric, such as completed rides per session, with its numerator and denominator.
24. **What is the one-question rule for the design?** If the change touches a resource that users share, use a switchback. If it does not, use a user-level A/B test.
25. **What is a sensible grid for an ETA multiplier?** The source uses 0.8, 1.0 and 1.2, with 1.0 as the control.
26. **What does a 1% phase measure?** It checks safety and logging. Its error is about 5 times larger than at 50%.
27. **Delta method or bootstrap?** Both work with many blocks, and the bootstrap needs no formula. Both are too narrow with a handful of blocks.
28. **An effect at 90% but not at 95%?** It did not pass the rule. Report the interval, check the power and plan a larger test.
29. **Five metrics at 5%, no real effect?** The chance of at least one false alarm is about 23 percent when they are independent.

## 21. Mistakes to avoid

- Do not spend more than a minute on the metric definition. Candidates failed the reported round for this reason.
- Do not compute the standard error over trips.
- Do not alternate on a fixed schedule and call it randomization.
- Do not choose the block length without data on carryover.
- Do not say that a switchback removes all interference. It leaves spillover between regions and over time.
- Do not promise results on retention or driver supply over months.
- Do not extend or stop the test after looking at the p-value.
