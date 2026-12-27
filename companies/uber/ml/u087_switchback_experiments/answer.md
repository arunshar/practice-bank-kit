# u087: Answer bank

Each concept has a one-breath answer, the math, an intuition and the next follow-up. Say the one-breath answer first and stop. Go deeper only when the interviewer asks.

**Notation:** $r$ is a region, $b$ is a time block, $Z_{rb}\in\{0,1\}$ is the assigned policy, $Y_{rb}$ is the block metric, $N$ is the number of region-blocks, $L$ is the block length, $c$ is the carryover time and $f=c/L$ is the share of a block that carryover touches.

**Numbers:** Every number comes from the practice scenario or from the small simulation in section 6. None of them is Uber data.

## The five-minute answer

1. **Need:** Riders share drivers, so a user-level split lets one arm take supply from the other. I want the effect of a full launch.
2. **Unit:** I randomize region-blocks. Each region is large enough to contain most of its own supply.
3. **Block length:** I start near 4 hours and check it on past data. The block must be much longer than the carryover.
4. **Washout:** I drop the first 30 to 60 minutes of each block from the analysis. The policy still runs during that time. With 30 minutes of carryover and coin flips, a 4-hour block loses 12.5 percent of the true effect without a washout. It loses none when the washout covers the carryover.
5. **Randomization:** I pair each region-block with the same hour and weekday in the next week. A coin decides which week gets treatment.
6. **Analysis:** I use one row per region-block, adjust for region and hour of the week, and cluster the errors. I confirm the result with a randomization test.
7. **Power:** With 1,680 blocks and 6 percent noise, the test can detect an effect of about 0.8 percent. I run whole weeks.
8. **Decision:** I fix the primary metric, guardrails and stop rules before the start. I do not use this design for slow effects such as retention.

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

**Next follow-up:** What are your guardrails for a dispatch change?

**Answer:** I watch rider cancellations, the 95th percentile of pickup time, driver earnings per online hour, driver idle time and system latency. I also check that no city or neighborhood is much worse off. The policy can change the number of requests, so I report total trips along with the ratio.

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

## 16. Rapid fire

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

## 17. Mistakes to avoid

- Do not compute the standard error over trips.
- Do not alternate on a fixed schedule and call it randomization.
- Do not choose the block length without data on carryover.
- Do not say that a switchback removes all interference. It leaves spillover between regions and over time.
- Do not promise results on retention or driver supply over months.
- Do not extend or stop the test after looking at the p-value.
