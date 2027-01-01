# w087 answer bank: compare two self-driving simulation experiments

**How to use this page:** Say the opener first. Then give a verdict on the practice tables. Use the numbered concepts when the interviewer goes deeper. Each one has a short spoken answer, the math, an intuition and a follow-up.

**Notation:** $n$ is the number of scenarios, $p$ is an event rate, $\delta$ is the difference in rates (B minus A), and pp means percentage points.

## The opener, in under 60 seconds

"My hypothesis is that run B changes the collision rate. Collisions are my primary metric, with interventions and near misses next to them. Latency, jerk and mission completion are guardrails, so each has a limit that it must not cross. First I check that both runs used the same scenarios, simulator and noise model. Then I compare the runs scenario by scenario, split by scenario class, with confidence intervals. I set the safety margin and the sample size before the next run. A win in simulation then earns a small supervised test on real roads. It does not earn a launch."

## The verdict on the practice tables

**Say this first:** I keep run A. Run B is faster on average, but it misses its deadline in 2.24% of cycles, and its safety result is not good enough to approve.

1. **Collisions overall:** B has 6 more collisions. The difference is +0.003 pp, and its 95% interval runs from -0.009 to +0.015 pp. In relative terms that is from 14% better to 23% worse. My margin allows only 10% worse, so B has not passed.
2. **Collisions by class:** In dense urban scenes B has 20% more collisions (108 against 90). On highways it has half as many (12 against 24). The total hides both facts.
3. **Near misses:** B has 10% fewer. A test that treats the runs as separate gives $z = 3.6$, so chance alone is an unlikely cause. I like this sign, but near misses and urban collisions point in different directions. I need to know why before I trust near misses as an early signal.
4. **Interventions:** The two rates, 0.90% and 0.88%, cannot be told apart with this sample.
5. **Latency:** B wins on the mean, P50 and P95. It loses on P99, with 126.7 ms against 73.4 ms. At 10 Hz there are 36,000 cycles per hour, so a 2.24% miss rate means about 807 late plans per hour of driving.

**What the table does not show:** It holds no jerk, no time-to-collision, no mission completion and no throughput. I ask for them before I close the comparison, because a planner can win on latency and still drive less smoothly.

**What would change my mind:** B could win if the late cycles are fixed and a larger urban test shows no added risk.

## 1. Primary metric and guardrails

**One breath:** One safety metric decides the question. Every other metric has a limit, and a gain in one of them cannot pay for a loss in safety.

**Math:** Write the decision rule before the run. Approve B only if the upper end of the 95% interval for $\delta$ is below the margin $m$, and if every guardrail stays inside its own limit.

**Intuition:** A composite score has hidden exchange rates. If a score gives 1 point per ms of latency and 100 points per 0.01 pp of collisions, then a large speed gain can buy a crash. People can debate a written limit more easily than a hidden weight.

**Next follow-up:** Would you ever combine metrics?

**Answer:** I may combine metrics of the same kind, such as collisions weighted by severity. I also keep the parts visible. I do not mix safety with speed.

## 2. Better, or only not worse

**One breath:** "No significant difference" does not mean "the same". For a safety metric, I ask B to show that it is not worse than A by more than a margin.

**Math:** A superiority test asks whether $\delta = 0$ can be rejected. A non-inferiority test asks whether $\delta \ge m$ can be rejected. Here $m$ is 10% of 0.065%, or 0.0065 pp. The upper end of the interval is 0.0148 pp, which is above $m$, so B fails.

**Intuition:** A tiny test almost never finds a difference. If that counted as proof of safety, the smallest test would be the easiest to pass.

**Next follow-up:** Who sets the margin?

**Answer:** The safety team sets it before the run, with a written reason. A margin chosen after the data is not a test.

## 3. Confounders and matched runs

**One breath:** The two runs should differ only in the change that I test. If the library, the simulator version, the noise model or the hardware also changed, I cannot say what caused the difference.

**Checklist to ask aloud:**

- Did both runs use the same scenarios, with the same weights?
- Did they use the same simulator version, sensor noise model and random seeds?
- Did the other road users react to the car, or did they replay a log?
- Did planner latency inside the simulation delay the car's actions?
- Did both planners run on the same hardware with the same load?
- Did some scenarios crash or time out, and were they dropped?

**Math for matched runs:** Only scenarios with different outcomes carry information about the difference. Let $b$ be the count where only B collided and $c$ the count where only A collided.

$$
\hat\delta = \frac{b - c}{n}, \qquad \mathrm{SE} = \frac{\sqrt{(b + c) - (b - c)^2/n}}{n}, \qquad \chi^2 = \frac{(b-c)^2}{b+c}
$$

The last formula is McNemar's test. With few differing scenarios, use the exact binomial test on $b$ out of $b + c$ with a chance of one half.

| Class | $b$ | $c$ | $\hat\delta$ | McNemar p-value | Exact p-value |
|---|---|---|---|---|---|
| All | 76 | 70 | +0.003 pp | 0.62 | 0.68 |
| Dense urban | 58 | 40 | +0.030 pp | 0.069 | 0.085 |
| Highway | 6 | 18 | -0.010 pp | 0.014 | 0.023 |
| Low speed | 12 | 12 | 0 | 1.00 | 1.00 |

**Intuition:** Scenarios in which both planners are safe say nothing about which one is safer. This is why a matched run needs fewer scenarios.

**Next follow-up:** What do you check before the comparison?

**Answer:** I run A against A. The same planner with a different seed should show no difference beyond the noise that I expect. If it does show one, the simulator or the pipeline has a problem.

## 4. Rare events, sample size and power

**One breath:** Collisions are so rare that a useful test needs hundreds of thousands of scenarios, and often millions. I compute the number before I run anything.

**Math:** For two separate groups with rates $p_1$ and $p_2$, each group needs

$$
n = \frac{(z_{1-\alpha/2} + z_{1-\beta})^2 \,\left[p_1(1-p_1) + p_2(1-p_2)\right]}{(p_1 - p_2)^2}
$$

For a 5% two-sided level and 80% power, the first factor is $(1.960 + 0.842)^2 = 7.85$. For matched runs, replace the bracket by the share of scenarios with different outcomes. That share is $146 / 200{,}000 = 0.073\%$ here.

| Change to detect from a base of 0.065% | Separate runs, scenarios in each | Matched pairs |
|---|---|---|
| 20% relative (to 0.078%) | 664,000 | 339,000 |
| 10% relative (to 0.0715%) | 2.53 million | 1.36 million |
| 0.1% relative (to 0.065065%) | 24.1 billion | 13.6 billion |

The practice run has 200,000 pairs. A test for a 10% change needs about 6.8 times as many.

**If you see no events:** Zero events in $n$ independent trials give a 95% upper bound of about $3/n$. This is the rule of three, and it comes from $(1-p)^n = 0.05$.

**Intuition:** The information comes from the number of collisions and not from the number of scenarios. Most scenarios end safely in both runs.

**Next follow-up:** What if you cannot afford that many?

**Answer:** I use a smarter sample (concept 5). I add earlier signals such as near misses, hard brakes and low time-to-collision. I also say plainly which effect size the test can still detect.

## 5. Learning about rare events with fewer runs

**One breath:** I run more of the dangerous scenarios and then weight the results back to their real share of driving.

**Math for strata:** Let class $h$ have a real share $W_h$ and a rate $p_h$. The estimate is $\sum_h W_h \hat p_h$ for any split of the runs. The best split gives class $h$ runs in proportion to $W_h \sqrt{p_h(1-p_h)}$. This is called Neyman allocation.

**Worked example:** Suppose 5% of driving is hard and holds 80% of the collisions, with an overall rate of 0.065%. Then the hard rate is 1.04% and the easy rate is 0.0137%. The best split sends 31% of the runs to the hard class. It needs about 2.5 times fewer scenarios than a split that follows real shares.

**Math for importance sampling:** Draw scenario $x$ from a riskier distribution $q$ and weight it by $w(x) = p_{\text{real}}(x) / q(x)$. The estimate is the mean of $w(x) \cdot \mathbb{1}[\text{collision}]$. It is unbiased if $q(x) > 0$ wherever a real collision can happen.

**Intuition:** I look where the crashes are, and then I correct for having looked there.

**Next follow-up:** What can go wrong?

**Answer:** If $q$ almost never draws some real case, that case gets a huge weight and the estimate becomes unstable. I cap the sampling ratio, report the effective sample size $(\sum w)^2 / \sum w^2$, and keep some runs from the real distribution.

## 6. Scenario classes and reversed totals

**One breath:** Totals can hide opposite effects, and they can even reverse when the mix of scenarios differs. I always look at each class before I name a winner.

**Worked example of a reversal:** These numbers belong to a separate made-up case in which the two runs had different mixes.

| | Highway | Dense urban | Total |
|---|---|---|---|
| Run A | 18 of 90,000 (0.020%) | 30 of 10,000 (0.30%) | 48 of 100,000 (0.048%) |
| Run B | 5 of 50,000 (0.010%) | 100 of 50,000 (0.20%) | 105 of 100,000 (0.105%) |

B is better in both classes and worse in total, because half of its scenarios were urban. This is Simpson's paradox. With the same 90/10 mix, B scores $0.9 \times 0.010 + 0.1 \times 0.20 = 0.029\%$, which beats 0.048%.

**Intuition:** The total compares two different worlds. A weighted average puts both planners in the same world.

**Next follow-up:** If you look at many classes, will one look bad by chance?

**Answer:** Yes. With 3 independent tests at 5%, the chance of at least one false alarm is 14%. With 20 it is 64%. I name the few classes that matter before the run and I correct for their number. In the practice table, the highway gain has an exact p-value of 0.023. That does not pass a level of $0.05 / 3 = 0.017$, so I call it promising and not proven.

## 7. Two latency profiles

**One breath:** The better profile is the one that meets the deadline more reliably. I compare P50, P95, P99 and the share of missed deadlines, because the mean hides rare long delays.

**Reading the practice table:** B is 11 ms faster at P95 and 53 ms slower at P99. Run A never passed 100 ms. Run B passed it in 2,242 of 100,000 cycles.

**What it means on the road:** At 15 m/s, a car travels 1.9 m in 126.7 ms. The longest streak of late cycles in B was 9, which is 0.9 s or 13.5 m of driving on old plans. Streaks matter more than single late cycles.

**Where the delay lives:** All late cycles came from 45 of the 1,000 scenarios. So I would look at what these scenes share, such as many road users or a retry in the solver. A fast planner that fails in busy scenes fails where speed matters most.

**Next follow-up:** How would you confirm it?

**Answer:**

1. Replay the same logged inputs through both planners on the target hardware, with the rest of the software running.
2. Alternate the order of the two planners, and drop the warm-up cycles.
3. Measure the full time from input to plan, and record the queue wait separately.
4. Add heavy scenes on purpose, and report them as their own class.
5. Compare P99, the missed-deadline share and the longest streak, each with an interval.
6. Feed the measured delay back into the simulator, so that collisions reflect late plans.

**A fix to suggest:** Keep the fast planner, give it a hard time limit, and return the best plan found so far when the limit arrives. Then test that fallback as a separate change.

## 8. Confidence intervals from the bootstrap

**One breath:** Percentiles have no simple error formula, so I resample the data many times and read the spread. I resample whole scenarios, because cycles inside one scenario are related.

**Code:** The block below uses the Python standard library. I ran it, and it prints the latency values of the practice table. It took under a minute.

```python
import math
import random

def quantile(values, q):
    """Return the nearest-rank quantile q of a non-empty list, for 0 < q <= 1."""
    ordered = sorted(values)
    return ordered[max(0, math.ceil(q * len(ordered)) - 1)]

def paired_quantile_ci(run_a, run_b, q, reps=300, seed=0):
    """Return a 95% interval for quantile q of run B minus run A.

    Each run maps a scenario id to its list of latencies. Scenarios in both runs are used.
    """
    rng = random.Random(seed)
    ids = sorted(run_a.keys() & run_b.keys())
    deltas = []
    for _ in range(reps):
        pick = rng.choices(ids, k=len(ids))
        a = [v for i in pick for v in run_a[i]]
        b = [v for i in pick for v in run_b[i]]
        deltas.append(quantile(b, q) - quantile(a, q))
    deltas.sort()
    return deltas[int(0.025 * reps)], deltas[int(0.975 * reps) - 1]

def practice_data(seed=7, scenarios=1000, cycles=100):
    """Return synthetic latencies in ms for run A and run B, keyed by scenario id."""
    rng = random.Random(seed)
    run_a, run_b = {}, {}
    for i in range(scenarios):
        load = rng.gauss(0, 4)
        busy = rng.random() < 0.05
        run_a[i] = [max(5.0, 46 + load + rng.gauss(0, 11)) for _ in range(cycles)]
        run_b[i] = [
            max(5.0, rng.gauss(125, 10) if busy and rng.random() < 0.5 else 35 + load + rng.gauss(0, 9))
            for _ in range(cycles)
        ]
    return run_a, run_b

a, b = practice_data()
for name, run in (("A", a), ("B", b)):
    pooled = [v for row in run.values() for v in row]
    late = sum(v > 100 for v in pooled)
    print(name, [round(x, 1) for x in (sum(pooled) / len(pooled), *(quantile(pooled, q) for q in (0.5, 0.95, 0.99)))], late)
for q in (0.5, 0.95, 0.99):
    print(q, [round(x, 1) for x in paired_quantile_ci(a, b, q)])
```

| B minus A | Difference | 95% interval, whole scenarios | 95% interval, single cycles |
|---|---|---|---|
| P50 | -10.7 ms | -10.9 to -10.6 | not run |
| P95 | -11.5 ms | -12.5 to -10.3 | -11.8 to -11.3 |
| P99 | +53.2 ms | +48.7 to +56.1 | +52.7 to +53.9 |

The last column treats each cycle as its own scenario, with 100 resamples. Its intervals are far too narrow.

**Intuition:** One busy scene produces a hundred similar cycles. That is closer to one fact than to a hundred facts. For the missed-deadline share, the honest standard error is 0.33 pp and the naive one is 0.05 pp. The 100,000 cycles carry about as much information as 2,000 independent ones.

**Next follow-up:** Does the bootstrap work for very rare events?

**Answer:** It works poorly. If the sample holds no collision, every resample also holds none, and the interval is zero wide. I use the exact binomial method or the rule of three there.

## 9. A/B testing terms, translated

| Online term | Meaning | Self-driving version |
|---|---|---|
| Primary metric | The one number that decides | Collision rate under the real scenario mix |
| Guardrail | A number that must not get worse than a limit | Missed deadlines, jerk, mission completion |
| Randomization unit | The thing assigned to A or B | A scenario in simulation, and a car-day or route block on the road |
| Interference | One unit affects another | Two cars of the same fleet share one street |
| Novelty effect | Behavior changes at first because the product is new | Riders, other drivers or safety drivers react to a new driving style and then get used to it |
| CUPED | Use data from before the test to remove noise | Adjust each route by its own earlier intervention rate, or each scenario by its score under an older build |
| Peeking | Stopping as soon as the result looks good | Ending the simulation run at the first good p-value |

**Math for CUPED:** With an earlier measure $X$, use $Y' = Y - \theta (X - \mathbb{E}X)$ and $\theta = \mathrm{Cov}(X, Y) / \mathrm{Var}(X)$. The variance falls by the factor $1 - \rho^2$, where $\rho$ is the correlation of $X$ and $Y$. A correlation of 0.7 removes 49% of the variance. The new change must not affect $X$.

**Peeking in numbers:** I simulated a test with no real effect and five equal looks at a 5% level. It raised a false alarm in about 14% of runs. Fix the number of looks before the run, or use a sequential test.

**Is there a novelty effect in simulation?** The simulated agents do not get used to the car. The matching danger is tuning to the library. After many rounds on the same scenarios, the planner fits them, so I keep a hidden set.

## 10. From simulation to the road

**One breath:** A win in simulation shows that the change is worth testing. The road test checks that the simulator was right, and it watches for surprises.

**Steps before promotion:**

1. **Check the simulator:** Replay real scenes and compare the outcomes. Then check that the simulator ranked past releases in the same order as the road did.
2. **Silent run:** Let the new planner compute plans on real cars without control, and compare them with what the car did.
3. **Small supervised test:** Drive chosen routes with a trained safety driver, and switch between A and B by route and time block.
4. **Gradual rollout:** Grow the area in steps, with stop rules that were written in advance.

**Why the road test cannot prove the collision rate:** Suppose that both groups drive equal miles. To see a 20% drop in an event rate with 80% power, I need about 350 events in the control group. At an assumed 0.1 interventions per 1,000 miles, that is about 3.5 million miles per group. Collisions are much rarer still. So the road test measures common signals and checks the simulator. It does not replace the large simulation.

**Next follow-up:** What if simulation and road disagree?

**Answer:** I believe the road and stop the rollout. Then I rebuild the road cases in simulation and find which part differs, such as the other agents, the sensors or the timing.

## 11. Which metrics show progress?

**One breath:** I want a small set that covers safety, independence, service, comfort and engineering. Each metric needs a denominator and a fixed description of where the cars drive.

| Group | Metric | How it can mislead |
|---|---|---|
| Safety | Collisions per million miles by severity, near misses, rule violations | Easier routes lower the rate without any progress |
| Safety | Time-to-collision, which is gap divided by closing speed | It is undefined when the gap is not closing |
| Independence | Intervention rate, hand-off rate, remote help per trip | A more tolerant safety driver lowers it |
| Service | Mission completion, route adherence, pickup wait | A car that refuses hard trips completes more of the rest |
| Comfort | Jerk, which is the rate of change of acceleration, and hard brakes | A late but firm brake may be the safe choice |
| Engineering | Planner P99, missed deadlines, simulated miles per day | Faster simulation with easy scenes teaches little |
| Coverage | Share of the target area, weather and hours that the car can serve | Coverage can grow while safety falls |

For example, a gap of 20 m that closes at 8 m/s gives a time-to-collision of 2.5 s.

**My headline choice:** I would report serious collisions per million miles against a human benchmark for the same roads, next to coverage. Either one alone is easy to improve in a bad way.

**Next follow-up:** Interventions fell by 30% this quarter. Is that progress?

**Answer:** I do not know yet. I ask whether the routes, the weather, the policy for taking over or the drivers changed. I compare the same routes under the same policy, and I replay the old interventions on the new software.

## 12. The next experiment, on one page

Use this plan for the practice tables.

1. **Fix first:** Find the cause of the late cycles, and add a time limit to planner B. Call the result B2.
2. **Hypothesis:** The collision rate of B2 is less than 10% worse than that of A, and B2 misses no more deadlines than A by an agreed limit.
3. **Design:** Run A and B2 on the same scenarios, seeds and hardware class, with measured latency inside the simulation.
4. **Sample:** Plan about 1.36 million matched pairs if the sample follows real shares and B2 is truly as safe as A. A split that favors dense urban scenes should reduce this. A pilot run tells me by how much.
5. **Classes:** Name highway, dense urban and low speed in advance. Dense urban gets its own margin.
6. **Checks:** Run A against A first. Keep a hidden scenario set for the end.
7. **Analysis:** Report the matched difference with a 95% interval, in total and by class. Report P99 and missed deadlines with a scenario bootstrap.
8. **Decision:** Move to a silent run on real cars only if the margin and all guardrails hold. Write down what result would end the project.

## 13. The source's practice case

**The prompt:** The new planner cuts P95 latency by 20% and raises the collision rate by 0.1%. Practice saying this answer without notes.

"First, is the 0.1% relative, or is it percentage points? With a base of 0.065%, a rise of 0.1 percentage points gives 0.165%. That is about 2.5 times as many collisions, and I stop the release. A relative rise of 0.1% gives 0.065065%. No realistic test could see that, because it needs billions of scenarios. So I would look at the interval and ask whether its upper end is inside our safety margin. In both cases the latency gain does not decide the question. P95 also says nothing about the last 5% of cycles, so I would ask for P99 and the missed deadlines."

## Rapid fire

- **Why not the mean?** The mean can fall while the worst cycles get much worse.
- **What is a guardrail?** It is a metric with a limit that the change must not cross.
- **What is a p-value?** It is the chance of a result at least this extreme if there were no true difference.
- **What does a 95% interval mean?** Intervals built this way cover the true value in about 95% of repeated studies.
- **What is power?** It is the chance of detecting an effect of a stated size when it exists.
- **Zero collisions in 1 million miles?** The 95% upper bound is about 3 per million miles.
- **Halve the detectable effect?** The sample grows by about 4 times.
- **Why match scenarios?** Matching removes the noise from differences between scenarios.
- **Why an A/A run?** It shows the noise level and finds pipeline errors.
- **Why not drop failed simulations?** One planner may cause the failures, so dropping them hides its faults.
- **Near misses fell. Is the car safer?** It may be, if near misses have predicted collisions in past releases.
- **P99 from 50 cycles?** It is only the largest value, so it says very little.
- **Same mean, different tails?** Choose the one with fewer missed deadlines.
- **Significant but tiny?** Compare the effect with the margin and not with zero.
- **Who decides the margin?** The safety owner does, before the run.

## Common mistakes

The source names the first four as the errors that this round looks for.

1. The candidate reads one average and names a winner.
2. The candidate forgets the gap between simulation and the road.
3. The candidate mixes safety and guardrails into one score.
4. The candidate never asks about the scenario library.
5. The candidate reads "not significant" as "safe".
6. The candidate refuses to choose. Name a current best choice, and then name the test that could reverse it.
