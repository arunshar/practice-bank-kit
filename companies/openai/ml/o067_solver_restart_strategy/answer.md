# o067: Answer bank

Each concept has a one-breath answer, the math, an intuition and the next follow-up. Say the one-breath answer first and stop. Go deeper only when the interviewer asks.

**Notation:** $T$ is the time of one attempt, $F(t) = P(T \le t)$, $S(t) = P(T > t) = 1 - F(t)$, $f$ is the density and $h(t) = f(t)/S(t)$ is the hazard rate. The hazard rate is the chance per minute that a run finishes now, given that it is still running. The cutoff is $c$, and $V$ is the best expected total time.

**Numbers:** The lognormal, Luby and hybrid figures in part B come from a short script that summed the exact series. I also checked the worst cases in A6 with a numerical search over distributions.

## Plan for the 60 minutes

1. Confirm that attempts are independent and that a restart is free.
2. Answer part A in order. Say for each number whether it is exact, a bound from the mean, or an effect of the shape of the distribution.
3. Know the derivation of $m = 10/e$ and the AM-GM argument by heart.
4. Move to expected time. Derive the fixed-cutoff formula, test it on the two-point example and prove that a fixed cutoff is optimal when $F$ is known.
5. Show how a fixed cutoff fails in the worst case, then give the Luby schedule and the mixed schedule.

**Three kinds of statement:**

| Kind | What you must know | Example |
|---|---|---|
| Exact probability | The whole function $S$ | $P(\text{success}) = 1 - S(5)^2$ |
| Worst-case bound | Only the mean | $P(\text{success}) \ge 24/25$ |
| Effect of the shape | Whether the hazard rate rises or falls | A falling hazard favors early restarts |

# Part A: only the mean is known

## A1. What the mean says about $P(T > 5)$

**One breath:** It is at most 1/5 by Markov's inequality, and no smaller bound holds for every distribution. I cannot give the exact value from the mean alone.

**Math:** Because $T \ge 0$, we have $E[T] \ge a\,P(T > a)$ for every $a > 0$. Therefore

$$
P(T > 5) \le \frac{E[T]}{5} = \frac15, \qquad P(T \le 5) \ge \frac45
$$

**The bound is tight up to a small gap:** Take a small $\varepsilon > 0$. Let $T = 5 + \varepsilon$ with probability $\frac{1}{5 + \varepsilon}$, and let $T = 0$ otherwise. The mean is 1, and $P(T > 5) = \frac{1}{5+\varepsilon}$, which goes to 1/5 as $\varepsilon$ goes to 0. The value 1/5 itself is never reached. If $P(T > 5)$ were 1/5, the mean would be larger than $5 \cdot \frac15 = 1$. At the other end, $T = 1$ always gives $P(T > 5) = 0$. So the possible values are $0 \le P(T > 5) < \frac15$.

**Intuition:** One fifth of the runs can take a little more than 5 minutes only if all the others take no time at all.

**Next follow-up:** What changes if you also know the variance $\sigma^2$?

**Answer:** The one-sided Chebyshev inequality, also called Cantelli's inequality, gives $P(T \ge 1 + a) \le \frac{\sigma^2}{\sigma^2 + a^2}$. With $\sigma = 1$ and $a = 4$ this is $1/17 \approx 0.059$, which is much better than 0.2.

## A2. One restart within 10 minutes

**One breath:** Give each of the two attempts 5 minutes. The request fails only if both are slow, so the failure probability is at most $1/25$ and success has probability at least $24/25$.

**Math:**

$$
P(\text{failure}) = P(T_1 > 5)\,P(T_2 > 5) = S(5)^2 \le \left(\frac15\right)^2 = \frac1{25}
$$

The equality is exact, and it needs independence. The inequality is the Markov bound. Without a restart, one attempt of 10 minutes fails with probability at most 1/10.

**Intuition:** A bad distribution needs a 1 in 5 chance of a slow run. Two slow runs in a row are then a 1 in 25 event.

**Next follow-up:** What happens if the two attempts are not independent?

**Answer:** The guarantee falls back to $4/5$. If a hard question makes both runs slow together, $P(\text{both slow})$ can be as large as $P(T > 5)$, which is almost 1/5.

**Go further:** The split 5 and 5 is the expected answer. It is not the best possible guarantee, and A6 shows that 2.5 and 7.5 give at least $49/50$.

## A3. $N$ restarts

**One breath:** With $N$ restarts there are $N + 1$ attempts, and the request fails only if all of them time out. The exact answer is one minus the product of the survival values, and Markov turns it into a guarantee.

**Math:** For timeouts $t_1, \dots, t_{N+1}$ and a known $S$,

$$
P(\text{success}) = 1 - S(t_1)\,S(t_2)\cdots S(t_{N+1})
$$

With only the mean, there are two cases.

- **Each attempt gets 5 minutes:** $P(\text{success}) \ge 1 - \left(\frac15\right)^{N+1}$. This needs a total budget of $5(N+1)$ minutes.
- **A fixed budget of 10 minutes is split equally:** Each attempt gets $t = \frac{10}{N+1}$. For $t \ge 1$,

$$
P(\text{success}) \ge 1 - \left(\frac{N+1}{10}\right)^{N+1}
$$

**Corner case:** When $t \le 1$, the Markov bound is 1 or more, so it says nothing. This is not only a weak bound. If $T = 1$ always, every attempt shorter than 1 minute fails, while one attempt of 10 minutes succeeds.

**Intuition:** More restarts help only while each attempt still has a fair chance to finish.

**Next follow-up:** Which statement here is exact?

**Answer:** The product formula is exact for independent attempts. Both guarantees are lower bounds, and the true success probability can be much higher.

## A4. The best equal timeout for a 10-minute budget

**One breath:** With $m$ equal attempts the failure bound is $(m/10)^m$. It is smallest at $m = 10/e \approx 3.68$, and the best whole number is 4 attempts of 2.5 minutes. That guarantees success with probability at least 0.9744.

**Math:** Minimize the logarithm of the bound over real $m$:

$$
\frac{d}{dm}\left[m \log\frac{m}{10}\right] = \log\frac{m}{10} + 1 = 0 \iff m = \frac{10}{e} \approx 3.68
$$

The second derivative is $1/m > 0$, so the curve has one lowest point, and only $m = 3$ and $m = 4$ can be the best whole number.

| $m$ | Timeout (minutes) | Failure bound $(m/10)^m$ | Guaranteed success |
|---|---|---|---|
| 1 | 10 | 0.1 | 0.9 |
| 2 | 5 | 0.04 | 0.96 |
| 3 | 3.33 | 0.027 | 0.973 |
| 4 | 2.5 | 0.0256 | 0.9744 |
| 5 | 2 | 0.03125 | 0.96875 |
| 6 | 1.67 | 0.046656 | 0.953344 |

**In general:** For a budget $B$ and a mean $\mu$, the best real timeout is $e\mu$, and the bound is about $e^{-B/(e\mu)}$.

**Intuition:** Short timeouts give more attempts, but each attempt is weaker. The balance sits at $e$ times the mean.

**Next follow-up:** Is 2.5 minutes the best timeout for the real system?

**Answer:** Only for the guarantee with equal timeouts. The real optimum depends on $S$. With a known $S$, I would minimize $S(10/m)^m$ over $m$.

## A5. A distribution for which restarting changes nothing

**One breath:** The exponential distribution has no memory. A run that has already used $s$ minutes is exactly as good as a fresh one.

**Math:** For $T$ exponential with rate 1, the mean is 1 and $S(t) = e^{-t}$, so

$$
P(T > s + t \mid T > s) = \frac{e^{-(s+t)}}{e^{-s}} = P(T > t)
$$

For a budget $B$ split into $t_1 + \dots + t_m = B$, the failure probability is $e^{-t_1} \cdots e^{-t_m} = e^{-B}$. It does not depend on the split. With $B = 10$ the success probability is $1 - e^{-10} \approx 0.99995$.

**Why it is the only one:** If every split of every budget gives the same result, then $S(s + t) = S(s)\,S(t)$ for all $s, t \ge 0$. The only nonincreasing solutions with $0 < S(t) < 1$ for $t > 0$ are $S(t) = e^{-\lambda t}$.

**Intuition:** The hazard rate is constant, so the clock of a run carries no information.

**Next follow-up:** Compare this with the bound from A4.

**Answer:** The guarantee was 0.9744, and the exponential gives about 0.99995. A bound for the worst distribution says little about a typical one.

## A6. Different timeouts for different attempts

**One breath:** If I multiply the Markov bounds, equal timeouts are best, by the AM-GM inequality. With a known distribution, the hazard rate decides, and unequal timeouts can win. The multiplied bound is also loose for unequal timeouts, and a sharper argument gives a much better guarantee with them.

**The expected answer, with the product of Markov bounds:** Each attempt fails with probability at most $\min(1, 1/t_i)$. If every $t_i \ge 1$ and $\sum t_i = 10$, then

$$
P(\text{failure}) \le \frac{1}{t_1 t_2 \cdots t_m} \quad\text{and}\quad t_1 t_2 \cdots t_m \le \left(\frac{10}{m}\right)^m
$$

The second statement is AM-GM, with equality when all timeouts are equal. So unequal timeouts do not improve this bound. Say clearly that this is a statement about the bound. For one particular distribution, another split can be better.

**With a known distribution:** Let $H(t) = -\log S(t)$ be the total hazard up to time $t$. The failure probability is exactly $e^{-\sum_i H(t_i)}$, so we want the largest $\sum_i H(t_i)$.

- **Falling hazard:** An old run gets less promising, and $H$ is concave. Splitting the budget never hurts, and for a fixed number of attempts equal timeouts are best.
- **Rising hazard:** An old run gets more promising, and $H$ is convex. One long attempt is best, and every restart is harmful or useless.
- **Constant hazard:** This is the exponential case, where nothing matters.
- **Mixed shapes:** Here unequal timeouts can win. Let $T$ be 1 with probability 0.1, 8 with probability 0.7 and 100 with probability 0.2. This example leaves the mean-1 setting, because the whole distribution is known. The best equal split of 10 minutes is a single attempt, which fails with probability 0.2. The timeouts 8, 1 and 1 fail with probability $0.2 \cdot 0.9 \cdot 0.9 = 0.162$.

The table gives the exact failure probability in 10 minutes for three distributions with mean 1. The first and the last are Weibull distributions with shape 0.5 and 2.

| Hazard | 1 attempt | 2 equal attempts | 4 equal attempts |
|---|---|---|---|
| Falling | 0.0114 | 0.00179 | 0.00013 |
| Constant | 0.0000454 | 0.0000454 | 0.0000454 |
| Rising | $7.8 \cdot 10^{-35}$ | $8.8 \cdot 10^{-18}$ | $3.0 \cdot 10^{-9}$ |

**The sharper guarantee, which goes beyond the source:** The product of Markov bounds assumes that one distribution can be as bad as possible at every timeout at the same time. That is true when all timeouts are equal. It is false when they differ, because slow runs above a long timeout use up the mean that slow runs above a short timeout need.

Order the timeouts $t_1 < \dots < t_m$ and write $d_i = t_i - t_{i-1}$ with $t_0 = 0$. The function $S$ never increases, so

$$
1 = E[T] = \int_0^\infty S(t)\,dt \ge \sum_{i=1}^m d_i\,S(t_i)
$$

By AM-GM, $\prod_i d_i S(t_i) \le m^{-m}$, and this gives

$$
P(\text{failure}) = \prod_i S(t_i) \le \frac{1}{m^m\, d_1 d_2 \cdots d_m}
$$

Now choose $d_i = \frac{10}{m(m - i + 1)}$. The timeouts then add up to $\sum_i (m - i + 1) d_i = 10$, and the bound becomes

$$
P(\text{failure}) \le \frac{m!}{10^m}
$$

| $m$ | Timeouts (minutes) | Unequal: $m!/10^m$ | Equal: $(m/10)^m$ |
|---|---|---|---|
| 2 | 2.5, 7.5 | 0.02 | 0.04 |
| 3 | 1.11, 2.78, 6.11 | 0.006 | 0.027 |
| 4 | 0.625, 1.46, 2.71, 5.21 | 0.0024 | 0.0256 |
| 9 | from 0.123 up to 3.14 | 0.00036 | 0.387 |

With 9 attempts the guarantee is a success probability of at least 0.99963. The best equal plan guarantees 0.9744.

**Check for two attempts:** The worst case for 2.5 and 7.5 puts $T$ just above 7.5 with probability 0.1 and just above 2.5 with probability 0.1. The mean is $0.75 + 0.25 = 1$, and the failure probability is $0.2 \cdot 0.1 = 0.02$. The worst case for 5 and 5 puts $T$ just above 5 with probability 0.2. It fails with probability 0.04 there, but the unequal plan never fails on that distribution.

**How to say it:** Give the AM-GM answer first, because the interviewer probably expects it. Then say: "That bound treats each timeout as if it had its own worst distribution. All attempts share one distribution, so spreading the timeouts gives a better true guarantee. With two attempts, 2.5 and 7.5 give 98% where 5 and 5 give 96%."

**Intuition:** A bad distribution can hide just above one timeout. It cannot hide just above many different timeouts without raising the mean.

**Next follow-up:** Does the order of the timeouts matter?

**Answer:** It does not matter for the chance to finish within the budget, because the product is the same in any order. It matters for the expected time, which is the topic of part B.

# Part B: expected time and worst case

## 1. Expected time with one fixed cutoff

**One breath:** Every attempt succeeds with probability $F(c)$, so the number of attempts is geometric. The expected total time is the expected time of one capped attempt divided by its success probability.

**Math:** Let $g(c)$ be the expected total time. One attempt costs $\min(T, c)$, and with probability $S(c)$ we start again:

$$
g(c) = E[\min(T,c)] + S(c)\,g(c)
$$

$$
g(c) = \frac{E[\min(T,c)]}{F(c)} = \frac{\int_0^c S(t)\,dt}{F(c)}
$$

An equivalent form is $g(c) = E[T \mid T \le c] + c\,\frac{S(c)}{F(c)}$. The second term is the time spent on failed attempts.

**Check on example 1:** At $c = 1$ every attempt costs 1 and succeeds with probability 0.1, so $g(1) = 1/0.1 = 10$. With no restart, $E[T] = 0.1 \cdot 1 + 0.9 \cdot 1000 = 900.1$.

**Intuition:** We pay for tickets until one wins. A cheap ticket is good only if its chance of winning is not too small.

**Next follow-up:** What changes if each start costs $r$?

**Answer:** Every attempt pays $r$ as well, so $g_r(c) = \frac{r + E[\min(T,c)]}{F(c)}$. A larger $r$ pushes the best cutoff up. Without an overhead, a distribution with a decreasing hazard has a best cutoff that shrinks to zero, which is not realistic.

## 2. When a restart helps

**One breath:** A restart at $c$ helps exactly when an attempt that has already run for $c$ has more expected time left than a fresh attempt needs.

**Math:** Let $m(c) = E[T - c \mid T > c]$ be the mean remaining time. Since $E[T] = E[\min(T,c)] + S(c)\,m(c)$,

$$
g_r(c) < r + E[T] \iff m(c) > r + E[T]
$$

- **Exponential:** $m(c) = E[T]$ for all $c$, so restarts neither help nor hurt when $r = 0$. Any overhead makes them harmful.
- **Uniform on $[0,1]$:** $g(c) = \frac{c - c^2/2}{c} = 1 - c/2$. This falls until $c = 1$, so we never restart.
- **Heavy tails and mixtures:** The remaining time grows with age, so restarts help. A Pareto tail and a mix of fast and slow runs are the usual examples.

**Intuition:** A long wait can be good news or bad news. With an increasing hazard the run is nearly done. With a decreasing hazard the run is probably one of the bad ones.

**Next follow-up:** What if $T$ is infinite with positive probability, because some runs loop forever?

**Answer:** Then $E[T] = \infty$, but $g(c)$ is finite for any $c$ with $F(c) > 0$. A restart turns an infinite mean into a finite one.

## 3. The optimal cutoff

**One breath:** Minimize $g(c)$. At an interior optimum the hazard rate equals one over the optimal expected time, so we stop when the current run earns success more slowly than a fresh start does.

**Math:** Set the derivative of $g$ to zero:

$$
S(c)F(c) = f(c)\int_0^c S(t)\,dt
$$

$$
g(c^*) = \frac{S(c^*)}{f(c^*)} = \frac{1}{h(c^*)}
$$

The same condition holds with an overhead $r$. It is only a first-order condition, so compare all solutions, both ends of the range, and any point where $F$ jumps.

**Check on example 4:** For the lognormal with median 10 and $\sigma = 2$, a grid search gives $c^* = 0.512$, $F(c^*) = 0.0686$ and $g(c^*) = 7.21$. The value of $1/h(c^*)$ is also 7.21. The mean without restarts is 73.89. A simulation with 200,000 trials gave a mean of 7.20 with a standard error of 0.02.

**Intuition:** The hazard is the current success rate per second. The value $1/V$ is the average success rate of the whole policy. We leave when the first drops below the second.

**Next follow-up:** How do you find $c^*$ from data?

**Answer:** Sort the samples $t_1 \le \dots \le t_n$. Between two samples the success count is constant and the cost only grows, so the best cutoff is one of the samples. Prefix sums make the search $O(n \log n)$:

```python
def best_cutoff(times, overhead=0.0):
    """Return (cutoff, expected total time) under the empirical distribution."""
    ts = sorted(times)
    n = len(ts)
    prefix, best = 0.0, (float("inf"), None)
    for i, t in enumerate(ts, 1):
        prefix += t                       # total time of the i finished runs
        cost = prefix + (n - i) * t       # the other runs are stopped at t
        best = min(best, ((cost + n * overhead) / i, t))
    return best[1], best[0]
```

One sample at 1 and nine at 1000 give `(1, 10.0)`, which matches example 1. The samples `[2, 3, 4]` give `(4, 3.0)`, which means that we never restart. The estimate is optimistic when only a few samples fall below the chosen cutoff, so check it on held-out runs. If old runs were stopped early, estimate $S$ with Kaplan–Meier first.

## 4. Why one fixed cutoff is optimal when the distribution is known

**One breath:** Every attempt buys success probability, and no cutoff buys it at a price below $V$. The total probability bought must equal one, so the expected cost is at least $V$.

**Math:** Let $V = \inf_c g(c)$. Take any schedule $t_1, t_2, \dots$ that solves the problem with probability 1, and let $R_i$ be the event that attempt $i$ starts. By the definition of $V$, $E[\min(T,t_i)] \ge V F(t_i)$. Therefore

$$
E[\text{total}] = \sum_i P(R_i)\,E[\min(T,t_i)] \ge V \sum_i P(R_i)\,F(t_i) = V
$$

The last sum is the probability that some attempt succeeds, which is 1. A schedule that can fail forever has infinite expected time, so the bound holds there too. The fixed cutoff $c^*$ reaches the bound.

**Intuition:** After a failure with independent attempts, we face the same problem as at the start. The best choice is therefore the same each time.

**Next follow-up:** Does random choice of cutoffs or pausing runs help?

**Answer:** Neither lowers the mean. A random cutoff is an average of fixed ones, so the same price bound holds. With pausing, the time spent on each run is still a stopping rule on that run, and its price is still at least $V$ per unit of success probability. This argument assumes an unlimited supply of independent fresh runs.

## 5. How a single threshold fails in the worst case

**One breath:** A fixed threshold is only as good as the distribution behind it. If the true run never finishes before $c$, the policy restarts forever.

**Math:** For any fixed $c$, choose a distribution with $T = 2c$ always. Then $F(c) = 0$ and $g(c) = \infty$, but the best expected time is $2c$. The ratio to the optimum is unbounded for every fixed $c$.

There is a milder failure when the model is only partly wrong. The table uses $c = 0.512$, which is tuned for a lognormal with median 10 and $\sigma = 2$.

| True distribution | Best possible | Fixed $c = 0.512$ | Luby, unit 1 |
|---|---|---|---|
| Lognormal, median 10, $\sigma = 2$ | 7.21 | 7.21 | 8.31 |
| Lognormal, median 100, $\sigma = 2$ | 72.1 | 122.3 | 80.0 |
| Lognormal, median 1000, $\sigma = 2$ | 721 | 6759 | 1074 |
| Lognormal, median 1000, $\sigma = 0.1$ | 1005 | more than any practical limit | 15935 |

**Intuition:** The best cutoff sits at the edge of the fast runs. If the edge moves up by a small amount, we cut every run just before it finishes.

**Next follow-up:** Which side is the safer error?

**Answer:** A cutoff that is too large is usually safer. If $c \ge c^*$, then $g(c) \le c/F(c^*)$, so the cost grows at most linearly in $c$. A cutoff that is too small can cost an infinite amount.

## 6. The Luby universal schedule

**Source status:** The source names this schedule as the standard answer when the distribution is unknown. It calls it the doubling schedule, but it is different from the simple doubling in section 7.

**One breath:** Use the cutoffs 1, 1, 2, 1, 1, 2, 4, 1, 1, 2, 1, 1, 2, 4, 8 and so on, times a base unit. The schedule spends about equal time on every power of two, so it is within a logarithmic factor of the best cutoff for every distribution, without knowing it.

**Math:** The sequence is

$$
t_i = 2^{k-1} \ \text{ if } i = 2^k - 1, \qquad t_i = t_{i - 2^{k-1} + 1} \ \text{ if } 2^{k-1} \le i < 2^k - 1
$$

Luby, Sinclair and Zuckerman (1993) prove that the expected time is $O(V \log V)$ when time is measured in base units. This assumes that no run finishes in less than one base unit. They also prove that no universal schedule does better by more than a constant factor.

**Proof sketch:**

1. Suppose that a cutoff $c \ge 1$ has success probability $p = F(c)$. Pick $k$ so that $c \le 2^k < 2c$.
2. When the $m$-th run of length $2^k$ ends, each shorter length has also used exactly $m 2^k$ time. Each longer length has used at most that much, and at most $\log_2 m$ longer lengths have appeared. The total is at most $m 2^k (k + 1 + \log_2 m)$.
3. Each run of length $2^k$ succeeds with probability at least $p$. The number needed is at most geometric with mean $1/p$. The expected total is therefore $O\!\left(\frac{c}{p}\log\frac{c}{p}\right)$, with a constant added to the logarithm.
4. Some cutoff has $c/p \le 5V$, so the bound becomes $O(V \log V)$.

**Why step 4 holds:** Let $p = F(c^*)$. From $S(c^*)\,c^* \le pV$ we get $c^*/p \le V/(1-p)$, which is at most $5V$ when $p \le 4/5$. For $p > 4/5$, $E[T \mid T \le c^*] \le V$. Markov's inequality then gives $F(2V) \ge p/2$, so the cutoff $2V$ has a ratio of at most $4V/p < 5V$.

**Code:**

```python
def luby(i):
    """Return the i-th Luby cutoff, for i = 1, 2, 3, ..."""
    k = i.bit_length()
    if i == (1 << k) - 1:
        return 1 << (k - 1)
    return luby(i - (1 << (k - 1)) + 1)
```

**Intuition:** We do not know which cutoff is right, so we split the time evenly over all scales. Only about $\log V$ scales matter before we succeed, and that is the price.

**Next follow-up:** How do you choose the base unit?

**Answer:** Set it near the shortest time in which a run could plausibly finish, and keep it well above the restart overhead. A unit that is too small wastes about one extra scale of time for each halving. A unit $u$ that is far too large makes even the smallest attempt too long.

## 7. Why simple doubling is not enough

**One breath:** Doubling the cutoff after each failure finds a long enough cutoff fast. It then keeps growing past the right value, which is very bad when each attempt has a small chance of success.

**Math:** Suppose that every cutoff of at least $c$ succeeds with probability $p$, and the other runs last almost forever. After the cutoff passes $c$, the $j$-th extra attempt costs about $c 2^j$ and is reached with probability $(1-p)^j$. The expected cost is about

$$
c \sum_{j \ge 0} \bigl(2(1-p)\bigr)^j
$$

This sum diverges when $p \le 1/2$. On example 1, doubling has an expected time of 715, Luby has 17.4 and the best cutoff has 10. The sum stops growing there only because every run ends by 1000.

**Intuition:** Doubling assumes that a failure means the cutoff was too short. A failure can also mean bad luck, and then the right move is to try the same cutoff again.

**Next follow-up:** Is doubling ever better than Luby?

**Answer:** Yes. It is better when the time is nearly constant and only its scale is unknown. For the lognormal with median 1000 and $\sigma = 0.1$, doubling takes 2405 and Luby takes 15935.

## 8. The final part: keep the optimum and protect the worst case

**One breath:** Split the time between the tuned cutoff $c^*$ and the Luby schedule. If the known distribution is right, we lose a factor of about two. If it is wrong, Luby still guarantees a time within a logarithmic factor of the best.

**Math:** Suppose that a share $1 - \varepsilon$ of the time goes to the fixed cutoff and a share $\varepsilon$ to Luby. If the two streams can be time-sliced, the expected total satisfies

$$
E[\text{total}] \le \min\left(\frac{V_{\text{fixed}}}{1-\varepsilon},\ \frac{V_{\text{Luby}}}{\varepsilon}\right)
$$

The value $V_{\text{fixed}}$ is the cost of the tuned cutoff under the true distribution, and it may be infinite. Without pausing, start the next attempt from the stream that is behind its share. The bound then holds up to the length of an attempt.

**Check:** With equal shares, the mix costs 7.61 on the lognormal with median 10, where the optimum is 7.21. It costs 1850 when the true median is 1000, where the tuned cutoff alone costs 6759.

**Intuition:** This is insurance. A small $\varepsilon$ is a small premium in the good case and a larger bill in the bad case.

**Next follow-up:** What if "worst case" means the longest possible time and the distribution really is known?

**Answer:** Use the hybrid in the next section.

## 9. Bounded solving time: restart a few times, then commit

**One breath:** If $T$ never exceeds $M$, make at most $k$ short attempts and then let one attempt run to the end. The total is then at most $kc + M$, but the pure restart policy has no upper limit.

**Math:** Let $q = S(c)$. The expected time is a weighted average of the restart policy and the plain run:

$$
E_k = (1 - q^k)\,g(c) + q^k\,E[T], \qquad \text{worst case} \le kc + M
$$

On example 1 with $c = 1$:

| Policy | Expected time | Longest possible time |
|---|---|---|
| Never restart | 900.1 | 1000 |
| Always restart at 1 | 10 | unbounded |
| 25 restarts, then commit | 73.9 | 1025 |
| 50 restarts, then commit | 14.59 | 1050 |
| 100 restarts, then commit | 10.02 | 1100 |

**Intuition:** The benefit of restarts arrives early, because $q^k$ shrinks geometrically. After enough failures we give up a tiny part of the mean to get a hard limit.

**Next follow-up:** Can the same idea work when $M$ is unknown?

**Answer:** No policy can have a hard limit if $T$ itself has none. We can only control tail probabilities, which is the next concept.

## 10. Deadlines and tail latency

**One breath:** The cutoff that minimizes the mean need not be the one that maximizes the chance of finishing by a deadline. For a deadline, spend the budget where cumulative hazard per second is highest.

**Math:** Let $H(t) = -\log S(t)$. For a budget $B$ split into attempts $t_1, \dots, t_n$,

$$
P(\text{not solved by } B) = \prod_i S(t_i) = \exp\left(-\sum_i H(t_i)\right), \qquad \sum_i t_i = B
$$

We therefore maximize $\sum_i H(t_i)$, which is an unbounded knapsack problem over a time grid. For a large budget the best repeated cutoff maximizes $H(c)/c$.

**Extra fact:** With a fixed cutoff, $P(\text{total} > kc) = S(c)^k$, so the tail is geometric even if $T$ has a heavy tail. The variance is

$$
\mathrm{Var}(\text{total}) = c^2\,\frac{S(c)}{F(c)^2} + \mathrm{Var}(T \mid T \le c)
$$

**Check:** In the lognormal case the 99th percentile is 33.2 with the fixed cutoff and 41.6 with Luby. The best cutoff for the tail is 0.508, which is very close to 0.512.

**Intuition:** The mean rewards an early finish inside an attempt. The deadline counts only whether we finished.

**Next follow-up:** When is one long attempt best for a deadline?

**Answer:** One long attempt is best when $H$ is convex, which means an increasing hazard. Splitting then loses cumulative hazard. When $H$ is concave, shorter attempts are better, and only the overhead stops us from cutting them further.

## 11. Problems of different difficulty

**One breath:** Attempts on the same problem share its difficulty, so they are not independent. Each failure is evidence that the problem is hard, and the cutoff should grow.

**Math:** Let $D$ be the hidden difficulty with prior $\pi(d)$. After failures at $t_1, \dots, t_n$,

$$
\pi(d \mid \text{failures}) \propto \pi(d) \prod_i S(t_i \mid d)
$$

The optimality proof in section 4 no longer applies, because the state changes after each failure. The best policy is a dynamic program over the posterior. A fixed cutoff has infinite expected time if some problems always need longer than $c$.

**Intuition:** Early failures look like bad luck. Many failures look like a hard problem, and a hard problem needs more time per attempt.

**Next follow-up:** What would you ship first?

**Answer:** I would estimate the curve per difficulty bucket, start with the bucket's cutoff and mix in a Luby stream. I would also set a total budget after which the system reports that it did not solve the problem.

## 12. Parallel attempts

**One breath:** Running $n$ attempts at once and keeping the first finish lowers the waiting time. It does not lower the total compute below $V$.

**Math:** The first finish has $F_n(t) = 1 - S(t)^n$. With a common cutoff $c$, the expected waiting time is

$$
W_n(c) = \frac{\int_0^c S(t)^n\,dt}{1 - S(c)^n}
$$

The total compute is $n W_n(c)$. The price argument in section 4 still applies to it, so $n W_n(c) \ge V$.

**Intuition:** For an exponential time, $n$ workers finish $n$ times faster and use the same compute. For a heavy tail, a few workers already avoid most slow runs.

**Next follow-up:** How does this relate to sampling many answers from a language model?

**Answer:** The cutoff becomes a token limit per sample, and the restart becomes a new sample. Batching makes parallel samples cheap, so the waiting time drops. A shared prompt can also be cached, which lowers the restart overhead $r$.

## 13. When the oracle can be wrong

**One breath:** Success now means that a run finishes and its answer is right. A checker decides whether we stop, and its cost joins the price of each attempt.

**Math:** Let $a(c)$ be the probability that an answer produced by time $c$ is right, and let a perfect check cost $v$. Then

$$
g(c) = \frac{r + E[\min(T,c)] + v\,F(c)}{a(c)\,F(c)}
$$

**Intuition:** Short runs may finish fast because they guess. If accuracy grows with thinking time, the best cutoff moves up.

**Next follow-up:** What if there is no reliable checker?

**Answer:** We can no longer stop at the first finish. We would collect several finished answers and take a majority vote or use a learned scorer. The task becomes a trade between accuracy and compute, and the cutoff also biases the vote toward answers that are found quickly.

## 14. Words to define quickly

- **Las Vegas and Monte Carlo:** A Las Vegas algorithm is always right, and its running time is random. A Monte Carlo algorithm has a fixed running time, and its answer can be wrong. A Las Vegas run with a timeout becomes a Monte Carlo run that can say "no answer".
- **Stopping time:** It is a random time at which we can tell, from what we have seen so far, that it is time to stop. "The first attempt that finishes" is a stopping time. "The attempt before the first success" is not, because it needs the future.
- **Wald's identity:** If the costs $X_1, X_2, \dots$ are independent copies with a finite mean, and $N$ is a stopping time with a finite mean, then $E[X_1 + \dots + X_N] = E[N]\,E[X_1]$. Section 1 is this identity with $E[N] = 1/F(c)$ and $E[X_1] = E[\min(T, c)]$.
- **Geometric distribution:** It counts independent attempts up to the first success. With success probability $p$ the mean is $1/p$. It is the only distribution on $1, 2, 3, \dots$ without memory, so it is the discrete form of the exponential.

## 15. Coupon collector

**One breath:** There are $n$ kinds of coupon, and each draw is uniform. Collecting all of them takes $n H_n \approx n \ln n$ draws on average, because the last few kinds take most of the time.

**Math:** When $k$ kinds are still missing, a draw is new with probability $k/n$, so the wait is geometric with mean $n/k$. Add the waits:

$$
E[\text{draws}] = \sum_{k=1}^n \frac{n}{k} = n H_n
$$

For $n = 10$ this is 29.3. For the tail, a fixed kind is still missing after $t$ draws with probability $(1 - 1/n)^t \le e^{-t/n}$. The union bound over $n$ kinds gives

$$
P(\text{draws} > n \ln n + cn) \le e^{-c}
$$

For $n = 10$ and $c = 3$, more than 53 draws are needed with probability below 5%.

**Intuition:** The first half of the coupons is easy. The last coupon alone takes $n$ draws on average.

**Next follow-up:** Where does this appear with language models?

**Answer:** Suppose that a problem has $n$ equally likely solution paths and we want to see each of them. We then need about $n \ln n$ samples, and more when some paths are rare.

## 16. Mixing time of a Markov chain

**One breath:** The mixing time is the number of steps until the chain is close to its long-run distribution from every start. For a reversible chain, the second-largest eigenvalue in absolute value controls it.

**Math:** Let $\pi$ be the long-run distribution and $d(t)$ the largest total variation distance to $\pi$ over all starts. The usual definition is $t_{\text{mix}} = \min\{t : d(t) \le 1/4\}$.

Take two states, with probability $a$ to move from 1 to 2 and $b$ to move from 2 to 1. Then $\pi = \left(\frac{b}{a+b}, \frac{a}{a+b}\right)$, and the distance from any start shrinks by the factor $|1 - a - b|$ in every step. With $a = 0.1$ and $b = 0.2$ the factor is 0.7. The worst start is state 2, with distance $\frac23 \cdot 0.7^t$. That is 0.327 after two steps and 0.229 after three steps, so the mixing time is 3.

**Link to the coupon collector:** Take $n$ bits. In each step, pick one position at random and set it to a fresh random bit. Once every position has been picked, the state is exactly uniform. The mixing time is therefore at most about $n \ln n + n \ln 4$.

**Intuition:** The chain forgets its start at a geometric rate. A narrow bridge between two large regions makes it slow.

**Next follow-up:** How do you prove an upper bound without eigenvalues?

**Answer:** Use a coupling. Run two copies of the chain from different starts with shared randomness, so that they stay together after they meet. The distance after $t$ steps is at most the probability that they have not met.

## Common mistakes

- Writing $P(T > 5) = 1/5$. The mean gives only an upper bound, and the exact value needs the distribution.
- Counting $N$ attempts for $N$ restarts. There are $N + 1$ attempts.
- Using the Markov bound for a timeout of 1 minute or less. It gives no guarantee there.
- Claiming that 4 attempts of 2.5 minutes are best for every distribution. They are best only for the mean-only bound with equal timeouts.
- Claiming that equal timeouts give the best possible guarantee. They give the best product of Markov bounds, and A6 shows a better plan.
- Using $c/F(c)$ as the exact cost. It is only an upper bound, because a successful attempt stops before $c$.
- Choosing the mean or the median as the cutoff without checking $g(c)$.
- Claiming that restarts always help. They hurt when the hazard increases.
- Claiming that Luby beats the best cutoff under a known distribution. It cannot, by section 4.
- Skipping the meaning of "worst case". Ask before you give the final part.

## Rapid-fire questions

1. **What is the expected time with cutoff $c$?** It is $E[\min(T,c)]/F(c)$.
2. **How many attempts do we expect?** We expect $1/F(c)$ attempts.
3. **When does a restart help?** It helps when the mean remaining time exceeds the mean fresh time plus the overhead.
4. **What happens for an exponential time?** Restarts change nothing when they are free, because the exponential has no memory.
5. **What happens with an increasing hazard?** We never restart.
6. **What is the first-order condition?** The optimal value equals $1/h(c^*)$.
7. **Why is a fixed cutoff optimal?** No attempt buys success probability at a price below $V$, and we must buy a total of 1.
8. **Can restarts fix an infinite mean?** Yes, any cutoff with $F(c) > 0$ gives a finite mean.
9. **What are the first seven Luby terms?** They are 1, 1, 2, 1, 1, 2, 4.
10. **What does Luby guarantee?** It guarantees an expected time of $O(V \log V)$ for every distribution.
11. **Can another universal schedule remove the logarithm?** No, the logarithmic factor is needed up to a constant.
12. **When does doubling diverge?** It can diverge when each long attempt fails with probability of at least 1/2.
13. **What is the worst-case ratio of a fixed cutoff?** It is infinite, because $F(c)$ can be zero.
14. **How do you protect a tuned cutoff?** Give part of the time to a Luby stream.
15. **How do you get a hard time limit when $T \le M$?** Restart $k$ times and then commit, which gives a limit of $kc + M$.
16. **How heavy is the tail under a fixed cutoff?** It is geometric, since $P(\text{total} > kc) = S(c)^k$.
17. **Which cutoff is best for a long deadline?** The one that maximizes $-\log S(c)/c$ is best.
18. **How do you find the cutoff from samples?** Sort them and test each sample with prefix sums in $O(n \log n)$ time.
19. **What does overhead do to the cutoff?** It makes the best cutoff larger.
20. **Where else are restarts used?** SAT solvers use Luby restarts, and services resend slow requests for a similar reason.
21. **What does $E[T] = 1$ say about $P(T > 5)$?** It is below 1/5, and it can be as close to 1/5 as you like.
22. **Which guarantee do two attempts of 5 minutes give?** They succeed with probability at least 24/25.
23. **What is the exact success probability for timeouts $t_i$?** It is $1 - \prod_i S(t_i)$.
24. **Where does $10/e$ come from?** It minimizes $m \log(m/10)$, and the best whole number is 4.
25. **Which distribution ignores restarts?** The exponential does, because it has no memory.
26. **Why are equal timeouts best under the Markov product?** AM-GM says that a product with a fixed sum is largest when all factors are equal.
27. **Why can unequal timeouts still give a better guarantee?** All attempts share one distribution, and it cannot be extreme at every timeout at once.
28. **How many draws does the coupon collector need?** It needs $n H_n$ draws on average, which is about $n \ln n$.
