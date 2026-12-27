# c071 answer bank: checking a factor and the model that uses it

This is a coach's answer. The source gave short hints and no full reported answer. All numbers are computed from stated illustrative inputs or are labeled as the source's rules of thumb.

## The two-minute version

**Look-ahead:** I prevent it by construction with point-in-time data, where every record carries the time it became available. Then I test it: I cut the data at date $t$, recompute the factor, and require the same value as in the full run.

**Thresholds:** I do not use one fixed number. I require an IC that is significant after allowing for autocorrelation and for the number of factors I tried, and that survives costs and adds to the factors I already hold.

**Training:** I predict a cross-sectionally standardized forward return, start with ridge regression, and add trees or a network only if they beat it out of sample. I train walk-forward in time.

**Overfitting:** I purge and embargo the splits, keep a final period untouched, regularize, average models, log every trial and deflate the Sharpe ratio for the number of trials.

## Concept 1: what look-ahead is, and how to block it

**One breath:** A factor has look-ahead if its value at signal time $t$ depends on anything that was not knowable at $t$.

**Math:** Let $\mathcal{F}_t$ be everything available at time $t$. A valid factor is a function of $\mathcal{F}_t$ only. The join rule is

$$
\text{use record } k \text{ at signal time } t \text{ only if } a_k \le t,
$$

where $a_k$ is the time the record became available. It is not the time the record describes. A quarter ends on 31 March, but its earnings may be published weeks later.

**Intuition:** Each value needs two dates: what it is about and when you learned it. This is called bitemporal storage.

**Usual leaks:** Restated fundamentals, index membership taken from today, dropped delisted stocks, price adjustments that use later events, full-sample means or scalers, centered rolling windows, and a close price used to trade at that same close.

**Next follow-up:** "Is a timestamp join enough?" No. It does not stop a leak inside the feature code, such as a full-sample z-score. It also fails when the availability time is wrong, for example when a vendor backfills history under the old date.

## Concept 2: how to detect a leak that is already there

**One breath:** Change only the future and see whether the past factor values move.

**Math:** For a factor $f$ and data $D$, require for many dates $t$ that

$$
f_t(D) = f_t(D_{\le t}).
$$

**Intuition:** An honest factor cannot tell whether the later rows exist.

```python
def full_sample_demean(x):
    m = sum(x) / len(x)
    return [v - m for v in x]

def trailing_demean(x):
    return [v - sum(x[:i + 1]) / (i + 1) for i, v in enumerate(x)]

def leaks(factor, x):
    full = factor(x)
    return any(abs(factor(x[:t])[-1] - full[t - 1]) > 1e-12 for t in range(1, len(x) + 1))

x = [1.0, 2.0, 4.0, 8.0]
print(leaks(full_sample_demean, x), leaks(trailing_demean, x))  # True False
```

**Other checks, each with its limit:**

- **Rerun the same as-of date on different days:** The signals must be identical. This catches dependence on restated or late data. A fixed forward shift in the code passes it.
- **Delay the factor by one period:** A sharp collapse of IC is a warning. Some real short-horizon signals also decay fast, so it is not proof.
- **Question a result that is too good:** A daily equity IC of 0.2 should be treated as a bug until shown otherwise.
- **Compare paper trading with the backtest:** A large gap on the same dates points to a data or timing difference.

**Next follow-up:** "Your truncation test passes. Can there still be look-ahead?" Yes. If the store overwrote an old value, cutting by date keeps the corrected value. The universe can also carry survivorship. I need snapshots as they were recorded, including delisted names.

## Concept 3: IC and rank IC

**One breath:** IC is the correlation across stocks on one date between the factor and the next return, and rank IC uses ranks.

**Math:** With factor values $f_{i,t}$ and forward returns $r_{i,t}$ for $i=1,\dots,N$,

$$
\mathrm{IC}_t = \operatorname{corr}_i\big(\operatorname{rank}(f_{i,t}),\ \operatorname{rank}(r_{i,t})\big).
$$

For bivariate normal data with correlation $\rho$, the rank correlation is $\frac{6}{\pi}\arcsin(\rho/2)$, which is about $0.955\rho$ for small $\rho$.

With no signal and independent stocks, the standard deviation of $\mathrm{IC}_t$ is $1/\sqrt{N-1}$. That is about 0.032 for 1,000 stocks.

**Intuition:** Rank IC asks whether the factor orders the stocks correctly. One extreme return cannot dominate it.

**Next follow-up:** "A daily IC of 0.02 sounds tiny. Why can it matter?" The fundamental law says $\mathrm{IR}\approx \mathrm{IC}\sqrt{B}$, where $B$ is the number of independent bets per year. It assumes independent bets, no constraints and no costs. Real stocks are correlated, so $B$ is far below names times days.

## Concept 4: ICIR, annualization and significance

**One breath:** ICIR measures how steady the IC is, and its t-statistic grows with the square root of the number of independent periods.

**Math:** With $\overline{\mathrm{IC}}$ and $s$ the mean and standard deviation of $T$ period ICs,

$$
\mathrm{ICIR}_{\text{period}}=\frac{\overline{\mathrm{IC}}}{s},\qquad \mathrm{ICIR}_{\text{ann}}=\sqrt{252}\,\mathrm{ICIR}_{\text{period}},\qquad t \approx \mathrm{ICIR}_{\text{period}}\sqrt{T}.
$$

The factor $\sqrt{252}$ applies to daily, serially uncorrelated ICs.

**Worked numbers:** A daily mean IC of 0.02 with a standard deviation of 0.10 gives a daily ICIR of 0.2 and an annualized ICIR of about 3.2. An annualized ICIR of 0.5 is a daily ICIR of about 0.031. It gives $t \approx 0.5\sqrt{Y}$ over $Y$ years, so reaching $t=2$ takes 16 years.

**Intuition:** A small IC that shows up every day is worth more than a large IC that changes sign often.

**Next follow-up:** "The source says ICIR above 0.5. Do you agree?" It depends on the scale. As an annualized daily figure it is weak. A per-month ICIR of 0.5 is about 1.7 annualized, which is a much stronger bar. I would state the period before quoting any cutoff.

**Variant, 5-day returns computed daily:** Neighboring labels share four of five days, so the daily ICs are autocorrelated. For a persistent factor the variance of the mean IC can be inflated about 5 times. I would use a Newey-West standard error with well over 4 lags, because its weights shrink each lag. With exactly 4 lags it inflates the variance only about 3.4 times in this example. Non-overlapping dates are the simple alternative. I would not annualize with $\sqrt{252}$.

## Concept 5: how to set the thresholds

**One breath:** The cutoff comes from significance, the number of trials, trading cost and what the factor adds.

**Math:** Under the null, the expected best of $M$ independent standard normal t-statistics is near

$$
(1-\gamma)\,\Phi^{-1}\!\Big(1-\tfrac{1}{M}\Big)+\gamma\,\Phi^{-1}\!\Big(1-\tfrac{1}{Me}\Big),\qquad \gamma \approx 0.5772.
$$

It is about 1.57 for $M=10$, 2.53 for $M=100$ and 3.26 for $M=1000$.

**The source's rules of thumb:** It suggests a per-period absolute IC above 0.02 to 0.05 at daily horizons, and an ICIR above 0.5 to keep a factor. These are preparation advice and are not a confirmed Citadel pass rule. The source does not say how the ICIR cutoff relates to the daily IC range. An annualized 0.5 is a very low bar next to a daily IC of 0.02, so always state the period and the annualization.

**Procedure:**

1. Fix the horizon, the universe, the neutralization, rank or raw IC, and per-period or cumulative values before looking.
2. Require a t-statistic above the level that luck would reach with this many trials.
3. Require a stable sign across years, sectors and size groups.
4. Require value after turnover and cost.
5. Require positive IC after removing what the existing factors explain.

**Intuition:** A cutoff that was safe for one idea is far too low for a thousand ideas.

**Next follow-up:** "A factor has a low IC but is uncorrelated with your book. Do you keep it?" Often yes. I would judge the change in the combined out-of-sample ICIR after cost, not the factor alone.

## Concept 6: the training objective

**One breath:** Predict each stock's forward return relative to the other stocks on that date, with a loss close to how the signal is used.

**Math:** The label is a forward return with market and sector effects removed, then standardized by date. Ridge regression solves

$$
\hat w=\arg\min_w \sum_{t,i}(y_{i,t}-x_{i,t}^\top w)^2+\lambda\lVert w\rVert^2=(X^\top X+\lambda I)^{-1}X^\top y.
$$

A correlation loss is $L=-\frac{1}{T}\sum_t \rho_t$. With $\tilde f$ and $\tilde y$ the standardized predictions and labels on one date of $n$ stocks,

$$
\frac{\partial \rho_t}{\partial f_i}=\frac{\tilde y_i-\rho_t\,\tilde f_i}{n\,\sigma_f}.
$$

**Intuition:** Mean squared error cares about the size of the forecast. Correlation ignores shift and scale, and cares about the ordering and relative spacing.

**Variant, the two losses:** For standardized $f$ and $y$, $\mathbb{E}(f-y)^2 = 2-2\rho$, so they agree there. Without that standardization, squared error also penalizes scale and level. The correlation loss needs a whole date in each batch, and its output needs rescaling before position sizing. Heavy-tailed labels hurt both, so I clip or rank them.

**Next follow-up:** "Why not maximize the Sharpe ratio of the portfolio directly?" It matches the goal and can include cost. It is also noisier, depends on the portfolio construction and overfits more easily. I would treat it as a second stage.

## Concept 7: splitting data in time

**One breath:** Train on the past, test on the later period, and remove training rows whose labels overlap the test labels.

**Math:** The label of date $s$ uses returns in $(s, s+h]$. For a test block of dates $[a,b]$, drop every training date outside the block with

$$
a-h < s < b+h .
$$

An embargo drops a further stretch after the block, because features are serially correlated.

**Walk-forward:** Fit on dates up to $a-h$, predict $[a,b]$, roll forward and repeat. All tuning happens inside the training window.

**Intuition:** A label is a window, so two nearby rows can share the same future.

**Next follow-up:** "Purged k-fold trains on data after the test block. Is that look-ahead?" Purging and the embargo remove the label overlap, but the order is still not the live order of events. I use it for model choice with little data, and I use walk-forward for the performance I report.

## Concept 8: controlling overfitting

**One breath:** Limit model freedom, limit the number of looks at the data, and average.

**Math:** Ridge has effective degrees of freedom $\sum_j d_j^2/(d_j^2+\lambda)$, where $d_j$ are the singular values of $X$. An average of $M$ models with equal variance $\sigma^2$ and pairwise correlation $c$ has variance

$$
c\,\sigma^2+\frac{(1-c)\,\sigma^2}{M}.
$$

**Controls:** Walk-forward and purged cross-validation, regularization, shallow trees, early stopping on a later block, ensembles over seeds and windows, an economic reason for each factor, a trial log and one untouched final period.

**Intuition:** Financial data has very low signal to noise, so a flexible model mostly fits noise.

**Next follow-up:** "Why does averaging more models stop helping?" The first term $c\sigma^2$ does not shrink with $M$. I need models that differ, not more copies.

## Concept 9: deflated Sharpe ratio

**One breath:** It is a probability score that the true Sharpe ratio beats what luck alone would give, allowing for the number of trials, sample length and non-normal returns (Bailey and Lopez de Prado).

**Math:** With per-period Sharpe $\widehat{SR}$, $T$ returns, skew $\gamma_3$ and kurtosis $\gamma_4$,

$$
\mathrm{DSR}=\Phi\!\left(\frac{(\widehat{SR}-SR_0)\sqrt{T-1}}{\sqrt{1-\gamma_3\widehat{SR}+\frac{\gamma_4-1}{4}\widehat{SR}^2}}\right).
$$

$SR_0$ is the expected best Sharpe under the null. It is the standard deviation of the trial Sharpes times the expression in Concept 5.

**Worked numbers:** Take an annualized Sharpe of 1.5 over 1,260 days, normal returns and a trial variance of $1/T$. The DSR is about 0.96 after 10 trials, 0.79 after 100 and 0.54 after 1,000.

**Intuition:** The same backtest is weaker evidence when it was the best of many.

**Next follow-up:** "Your trials are highly correlated. What is $M$?" It is smaller than the raw count. I would cluster the trial return series and use the number of clusters as an estimate, and report the raw count too.

## Rapid fire

1. **What is an alpha factor?** It is a per-stock number meant to predict return beyond known risk exposures.
2. **Which timestamp governs a join?** The time the record became available.
3. **Which structural guard blocks look-ahead?** A point-in-time store that is append-only.
4. **What is survivorship bias?** The sample keeps only the names that lasted.
5. **Can you z-score with full-sample statistics?** No. Use the same date's cross-section or trailing data.
6. **IC or rank IC?** Rank IC is robust to outliers. Pearson IC reflects magnitude.
7. **What is the null standard deviation of IC with 3,000 independent stocks?** It is about 0.018.
8. **What does ICIR add to IC?** It measures consistency over time.
9. **How do you annualize a monthly ICIR?** Multiply by $\sqrt{12}$, if monthly ICs are uncorrelated.
10. **What is IC decay?** It is IC as a function of the delay between signal and return. It guides holding period and turnover.
11. **Why neutralize by sector?** It stops a sector bet from looking like stock selection.
12. **Why not shuffle the rows in cross-validation?** Neighboring rows share labels and regimes.
13. **How long is the purge?** It is at least the label horizon.
14. **What is an embargo?** It is an extra gap after a test block.
15. **Why start with ridge?** It is stable with correlated factors and hard to beat at low signal to noise.
16. **What does a negative IC mean?** The order is reversed. Flip it only with a reason and fresh out-of-sample evidence.
17. **What happens if you reuse the holdout?** It becomes part of training.
18. **Gross or net IC?** IC is gross. Cost enters through turnover in the portfolio test.
19. **What makes a backtest believable?** It has a stated hypothesis, point-in-time data, a trial count, costs and an untouched period.
