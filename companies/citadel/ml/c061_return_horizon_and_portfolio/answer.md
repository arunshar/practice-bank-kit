# c061 answer bank: return horizons and a two-asset portfolio

The source showed only a summary, so this is a coach's answer and not a reported one. All numbers below follow from the inputs in the question or from stated illustrative inputs.

## The two-minute version

**Part 1:** Horizon changes four things: the source of the signal, the noise, the number of independent samples and the role of cost. A 1-minute model uses order book and trade flow features, has a huge sample, and must beat the spread. A 5-day model uses slower features such as cross-sectional, fundamental and event data. It has few independent samples, so it needs strong regularization and careful validation.

**Part 2:** I need the correlation. The mix returns 1.5% for every correlation. Its standard deviation is $\sqrt{1.25+\rho}$ percent, which runs from 0.5% to 1.5% and equals about 1.12% at zero correlation. I would also ask what period the figures cover, and whether they are realized or forecast, and before or after costs.

## Part 1: return horizons

### Concept 1: signal and noise scale differently with horizon

**One breath:** Drift grows with time and volatility grows with the square root of time, so a 1-minute return is almost pure noise around zero.

**Math:** For uncorrelated one-minute returns with mean $\mu$ and standard deviation $\sigma$, a horizon of $h$ minutes gives

$$
\mathbb{E}[r_h]=h\mu,\qquad \operatorname{sd}(r_h)=\sigma\sqrt{h},\qquad \frac{\mathbb{E}[r_h]}{\operatorname{sd}(r_h)}=\frac{\mu}{\sigma}\sqrt{h}.
$$

Take 1.5% daily volatility and 10% annual drift as an illustration, and ignore the overnight share of volatility.

| Horizon | Standard deviation | Drift | Drift / standard deviation |
|---|---|---|---|
| 1 minute | 7.6 bp | 0.010 bp | 0.0013 |
| 5 days | 335 bp | 19.8 bp | 0.059 |

**Intuition:** At 1 minute you can set the unconditional mean to zero and lose almost nothing. At 5 days the drift is still small, but market and sector moves are large enough to hide a stock-specific signal, so you usually remove them.

**Next follow-up:** When does square root scaling fail?

**Answer:** It fails when returns are autocorrelated. The variance ratio measures this, and it equals 1 for uncorrelated returns:

$$
VR(q)=\frac{\operatorname{Var}(r_t+\dots+r_{t+q-1})}{q\operatorname{Var}(r_t)}=1+2\sum_{k=1}^{q-1}\left(1-\frac{k}{q}\right)\rho_k.
$$

A value below 1 points to mean reversion or bid-ask bounce. A value above 1 points to trending. Volatility clustering alone does not break the scaling of the average variance, but it does make today's variance differ from the average.

### Concept 2: what drives the return, and which features to use

**One breath:** Order flow and liquidity drive the next minute, while information, risk factors and events drive the next week.

| Item | 1-minute return | 5-day return |
|---|---|---|
| Main drivers | Order imbalance, trade flow, short-term reversal, lead-lag with futures and peers | Earnings, news, revisions, sector and factor moves, reversal or momentum |
| Features | Book imbalance, signed volume, spread, queue sizes, time of day | Fundamentals, factor exposures, multi-day returns, event calendar, alternative data |
| Label | Change in mid price | Return adjusted for splits and dividends, net of market and sector |
| Gaps | Usually none inside the session | Overnight gaps, and weekends in most windows |
| Data risk | Clock errors, stale quotes, delay between feature and label | Restated data, survivorship bias, late publication dates |

**Math:** A simple first feature for the short horizon is book imbalance from the best bid size $q_b$ and best ask size $q_a$:

$$
I=\frac{q_b-q_a}{q_b+q_a}\in[-1,1].
$$

For the long horizon, remove common risk first and predict the residual $\epsilon_i$:

$$
r_i=\beta_i^\top f+\epsilon_i.
$$

**Intuition:** A heavy bid queue tells you about the next few trades. It tells you almost nothing about next Tuesday.

**Next follow-up:** Would you use the same features at both horizons?

**Answer:** I would share the data pipeline and test each feature at several horizons. The curve of predictive correlation against horizon shows where each feature decays. Fast features then go to the short model, and slow features go to the long one.

### Concept 3: microstructure noise

**One breath:** At 1 minute the traded price bounces between bid and ask, so I would predict the mid price and not the last trade.

**Math:** In the Roll model the observed log price is $p_t=m_t+c\,s_t$. Here $m_t$ is the efficient price, $c$ is the half-spread, and $s_t=\pm1$ is an independent trade sign. Then

$$
\operatorname{Var}(\Delta p)=\sigma_m^2+2c^2,\qquad \operatorname{Cov}(\Delta p_t,\Delta p_{t-1})=-c^2.
$$

With $\sigma_m=7.6$ bp and $c=1$ bp, bounce is 3.4% of the 1-minute variance and it creates a lag-one autocorrelation of -0.017. At 5 days the same bounce is about 0.002% of the variance, so you can ignore it.

**Intuition:** A model trained on last-trade prices learns to predict the bounce. The backtest looks good, and nobody can trade that profit.

**Next follow-up:** Is the mid price free of problems?

**Answer:** No. It moves in discrete steps, so many 1-minute returns are exactly zero for stocks with a wide tick. A size-weighted mid can be a better fair value. For such stocks, a classifier for down, flat and up can fit better than a squared-error regression.

### Concept 4: sample size and overlapping labels

**One breath:** One stock gives about 98,000 one-minute returns a year but only about 50 separate 5-day returns, so the long model has far less evidence.

**Math:** The counts are $390\times252=98{,}280$ and $252/5\approx50$. If you form a 5-day label every day, neighboring labels share days. For uncorrelated daily returns the label autocorrelation is

$$
\operatorname{Corr}(y_t,y_{t+k})=1-\frac{k}{5},\qquad k<5.
$$

The variance of the average label is then inflated by about $1+2(0.8+0.6+0.4+0.2)=5$. Daily sampling therefore adds almost no independent evidence about the mean.

**Intuition:** Five labels that start on five successive days share most of their days, so they tell nearly one story. Many stocks help, but they move together, so 3,000 stocks are far fewer than 3,000 independent samples.

**Next follow-up:** How do you validate the 5-day model?

**Answer:** I would use walk-forward splits in time. I would purge training rows whose label window overlaps the test window, and I would leave an embargo gap for features with long memory. I would report standard errors that allow for overlap, such as Newey-West with well over 4 lags on daily data. Its weights shrink each lag, so exactly 4 lags can understate the standard error. All stocks from one date must stay in the same fold.

### Concept 5: model choice

**One breath:** Both problems have very low signal, so I start with a linear model at both horizons and add capacity only where the sample supports it.

- **1 minute:** I start with ridge regression on standardized flow features. Boosted trees or a small sequence network come next because the data is large. The latency limit caps the model size, and frequent retraining handles drift in the market.
- **5 days:** I start with ridge regression on cross-sectional ranks. Shallow boosted trees with strong regularization come next. Averaging over seeds and training windows often helps more than a larger model.

**Math:** Ridge uses

$$
\hat\beta=(X^\top X+\lambda I)^{-1}X^\top y.
$$

If each coefficient has prior variance $\tau^2$ and the noise variance is $\sigma^2$, the best penalty is $\lambda=\sigma^2/\tau^2$. It does not grow with the sample size, while $X^\top X$ does. The penalty therefore shrinks the 5-day model much more, because that model has far fewer independent samples.

**Intuition:** An honest $R^2$ is close to zero at both horizons. A 5-day model with a high $R^2$ is a reason to search for leakage.

**Next follow-up:** Which metric do you report?

**Answer:** I report the information coefficient (IC), which is the correlation between forecast and outcome. I report it by day with its spread over time. I then report profit after cost, turnover and drawdown. Under joint normality an IC of 0.02 gives a hit rate of only $\tfrac12+\arcsin(0.02)/\pi\approx50.6\%$.

### Concept 6: cost and use of the forecast

**One breath:** A 1-minute edge is usually smaller than the spread, so it is more useful for quoting and execution than for crossing the spread.

**Math:** For a standardized forecast $z$, the expected move is

$$
\mathbb{E}[r\mid z]=\text{IC}\cdot\sigma_h\cdot z.
$$

| Horizon | $\sigma_h$ | Edge at IC 0.02 and $z=1$ | IC needed to cover 2 bp round trip at $z=1$ |
|---|---|---|---|
| 1 minute | 7.6 bp | 0.15 bp | 0.26 |
| 5 days | 335 bp | 6.7 bp | 0.006 |

**Intuition:** Cost is fixed per trade while the size of the move grows with the horizon. A market maker can still use the small edge, because it shifts quotes and avoids bad fills without paying the spread.

**Next follow-up:** Then why does anyone trade at 1 minute?

**Answer:** Breadth is the reason. The fundamental law says $\text{IR}\approx\text{IC}\sqrt{N}$ for $N$ independent bets a year. Short horizons offer far more bets, provided that each bet survives its cost.

### Concept 7: rolling a short forecast up to a long one

**One breath:** Expected log returns add up, so you can sum the forecasts, but a fast signal contributes a fixed amount and then only noise grows.

**Math:** Let the one-minute expected return decay by a factor $\phi$ each minute. The forecast over $h$ minutes is

$$
\mathbb{E}[r_{t,t+h}]=\alpha_t\frac{1-\phi^h}{1-\phi},\qquad \text{IC}(h)=\text{IC}(1)\,\frac{1-\phi^h}{(1-\phi)\sqrt{h}}.
$$

The IC formula treats total volatility as growing with $\sqrt h$. With a half-life of 30 minutes and a 1-minute IC of 0.03:

| Horizon | IC | Expected move at $z=1$ |
|---|---|---|
| 1 minute | 0.030 | 0.23 bp |
| 30 minutes | 0.120 | 5.0 bp |
| 1 day of trading | 0.067 | 10.0 bp |
| 5 days of trading | 0.030 | 10.0 bp |

**Intuition:** The signal finishes its work within a few hours. After that, extra time adds risk and no extra return.

**Next follow-up:** Do you prefer an iterated or a direct forecast?

**Answer:** The direct model regresses the 5-day return on today's features. It is more robust, because small errors in $\phi$ compound over 1,950 steps. The iterated model uses data more efficiently when its dynamics are right. I would fit the direct model and use the iterated one as a check.

### Concept 8: volatility and tails

**One breath:** Volatility is far easier to predict than return, and both horizons need it for scaling and sizing.

**Math:** For independent returns with a finite fourth moment, excess kurtosis falls as $\kappa_h=\kappa_1/h$. Volatility clustering makes the real decline slower.

**Intuition:** One-minute returns have heavy tails and a U-shaped volatility pattern over the day. I would divide by a time-of-day volatility estimate and use a loss such as Huber. Five-day returns are closer to normal, but an earnings gap can still dominate the week.

**Next follow-up:** How would you model volatility at each horizon?

**Answer:** At 1 minute I would combine a time-of-day curve with a fast exponentially weighted variance. At 5 days I would use realized variance over the past day, week and month, plus implied volatility and an earnings flag.

## Part 2: two assets

### Concept 9: questions for the sales team

**One breath:** I ask first for the correlation, the period and the origin of the numbers, because each one can change the answer completely.

1. **Correlation:** What is it, over which window, and what was it in a crisis?
2. **Period:** Are the figures daily, monthly or annual, and do both assets use the same period?
3. **Origin:** Are the figures realized, backtested or forecast? How long is the sample?
4. **Definition:** Are returns simple or log, arithmetic or compounded, and total or above the cash rate?
5. **Cost:** Are they after fees, spread, financing and tax?
6. **Tails:** What are the skew and the worst drawdown? Does either asset sell insurance against rare events?
7. **Pricing:** Are prices traded or estimated? Estimated prices hide volatility.
8. **Capacity:** How much can I buy or sell, and how fast can I leave?
9. **Limits:** Can I borrow or short, and at what rate?
10. **Incentive:** Why are you offering these two assets, and which others did you leave out?

**Math:** The period matters because, for uncorrelated returns, the ratio of return to risk grows with $\sqrt{\text{periods}}$. A ratio of 1 is good if annual. It becomes $\sqrt{12}\approx3.5$ a year if monthly and $\sqrt{252}\approx15.9$ if daily, and the last figure is hard to believe.

**Intuition:** Two numbers per asset leave out how the assets move together and how the numbers were made. If time allows only three questions, ask the first three.

**Next follow-up:** How does estimated pricing hide volatility?

**Answer:** Smoothed prices create positive autocorrelation. If reported returns follow an AR(1) with coefficient $\phi$, the long-run standard deviation exceeds the simple scaled one by $\sqrt{(1+\phi)/(1-\phi)}$. For $\phi=0.5$ that factor is 1.73.

### Concept 10: return and standard deviation of the 50/50 mix

**One breath:** The return is 1.5% in every case, and the standard deviation is $\sqrt{1.25+\rho}$ percent, so I cannot give one number without the correlation.

**Math:** In percent units,

$$
\mu_P=0.5(1)+0.5(2)=1.5,
$$

$$
\sigma_P^2=0.25(1)+0.25(4)+2(0.25)(\rho)(1)(2)=1.25+\rho.
$$

| $\rho$ | Standard deviation | Return / risk | Chance of a loss if normal |
|---|---|---|---|
| 1 | 1.500% | 1.00 | 15.9% |
| 0.5 | 1.323% | 1.13 | 12.8% |
| 0 | 1.118% | 1.34 | 9.0% |
| -0.5 | 0.866% | 1.73 | 4.2% |
| -1 | 0.500% | 3.00 | 0.13% |

**Intuition:** Means always average. Risks average only when the assets move in lockstep, and any lower correlation cancels some of the movement.

**Next follow-up:** When does the mix have less risk than asset A alone?

**Answer:** It needs $1.25+\rho<1$, so the correlation must be below -0.25. At $\rho=0$ the mix has more risk than A, but it also has more return per unit of risk.

**Common mistake:** Many people average the standard deviations and say 1.5%. That is the worst case, and it holds only at $\rho=1$.

### Concept 11: which asset alone

**One breath:** Both have a return-to-risk ratio of 1, so the choice depends on the borrowing rate and on my risk limit.

**Math:** With a cash rate $r_f$ for the same period, in percent,

$$
S_A=1-r_f,\qquad S_B=\frac{2-r_f}{2}=1-\frac{r_f}{2}.
$$

At $r_f=0.5$ the ratios are 0.50 and 0.75. Asset B is better for any positive cash rate.

**Intuition:** At a zero rate, asset A with 2x borrowing has the same mean and standard deviation as B. At a positive rate the loan costs money, so B gives the same risk with a higher return.

**Next follow-up:** Does B beat A in most periods?

**Answer:** With joint normal returns at $\rho=0$, the difference has mean 1 and standard deviation $\sqrt5$. The chance that B beats A is $\Phi(1/\sqrt5)\approx67\%$.

### Concept 12: better weights than 50/50

**One breath:** Equal capital puts most of the risk in B, so I would weight by the goal, which is either lowest variance or best return per unit of risk.

**Math:** The lowest-variance weight in A is

$$
w_A^{\min}=\frac{\sigma_B^2-\rho\sigma_A\sigma_B}{\sigma_A^2+\sigma_B^2-2\rho\sigma_A\sigma_B}=\frac{4-2\rho}{5-4\rho}.
$$

At $\rho=0$ it is 80% in A, with a return of 1.2% and a standard deviation of 0.894%. For $\rho>0.5$ the formula asks for more than 100% in A and a short position in B. Without shorting, you then hold only A.

The best ratio at a zero cash rate uses $w\propto\Sigma^{-1}\mu$. Here it gives $w_A=2/3$ and $w_B=1/3$ for every $\rho$ strictly between -1 and 1:

$$
S^{*}=\sqrt{\frac{2}{1+\rho}}.
$$

At $\rho=0$ this is 1.41, compared with 1.34 for the 50/50 mix.

**Intuition:** The two assets have equal ratios, so the best mix gives each one equal risk. Asset B has twice the volatility and receives half the capital. At $\rho=0$ in the 50/50 mix, B supplies $1/1.25=80\%$ of the variance.

**Next follow-up:** What happens at $\rho=-1$?

**Answer:** The same 2/3 and 1/3 weights remove all risk and return 1.33%. That would be a riskless profit above a zero cash rate, so I would doubt the inputs.

### Concept 13: missing or unstable correlation

**One breath:** I would report the range of 0.5% to 1.5%, then a base case, then a stressed case.

**Math:** The standard error of a sample correlation from $n$ independent normal pairs is about $(1-\rho^2)/\sqrt n$. With 60 monthly points and $\rho=0.5$ it is about 0.10. A range of one standard error either way, 0.4 to 0.6, moves the portfolio standard deviation only from 1.28% to 1.36%.

**Intuition:** Estimation error is modest here. A change of market regime is the bigger risk, because correlations between risky assets often rise in a selloff. I would set limits with $\rho$ near 1.

**Next follow-up:** What if the interviewer insists on one number?

**Answer:** I would say 1.12% under independence, name the assumption, and give 1.5% as the upper limit.

### Concept 14: trust in the return figures

**One breath:** Means are much harder to estimate than volatilities, so I would shrink the returns before I act on them.

**Math:** The $t$-statistic of the mean after $T$ periods is

$$
t=\frac{\hat\mu}{\hat\sigma/\sqrt T}=S\sqrt T.
$$

With an annual ratio of 1, it takes about 4 years to reach $t=2$. Sampling prices more often does not help with the mean, because only the total time span matters. More frequent samples do improve the volatility estimate.

**Intuition:** If someone tried 100 strategies and showed you the best, a $t$ of 2 is weak evidence. This is why the origin question comes early.

**Next follow-up:** How would you adjust a backtested figure?

**Answer:** I would ask how many variants were tried, raise the $t$ threshold for that count, test on data after the design date, subtract realistic cost, and shrink the mean toward a prior.

### Concept 15: one period against many

**One breath:** The 1.5% is a one-period mean, and compounded growth is lower by about half the variance.

**Math:** For small returns, $g\approx\mu-\sigma^2/2$. For the mix at $\rho=0$, $g\approx1.5\%-0.00625\%\approx1.494\%$.

**Intuition:** The gap is tiny here because volatility is small. It grows with the square of leverage, so it matters for a borrowed position.

**Next follow-up:** Do the weights stay at 50/50?

**Answer:** Only if you rebalance. Without rebalancing the weights drift toward the asset that has gained more. The one-period formula is exact for simple returns, because simple returns add across assets. Log returns add across time and only approximately across assets.

## Answers to the listed follow-ups

1. **Summing 1-minute forecasts:** Concept 7 shows that the sum is valid for expected log returns, but a direct 5-day model is safer.
2. **Overlapping labels:** Concept 4 gives purged walk-forward splits, an embargo and overlap-aware errors.
3. **Real signal that loses money:** Concept 6 shows an edge of 0.15 bp against a 2 bp round trip. Delay and adverse fills reduce it further.
4. **One asset only:** Concept 11 shows a tie at a zero cash rate and a win for B at any positive rate. A strict limit on risk with no cash holding would favor A.
5. **Mix safer than A:** Concept 10 gives the condition $\rho<-0.25$.
6. **No correlation available:** Concept 13 gives a range of 0.5% to 1.5% and a stated base case.
7. **Backtested returns:** Concept 14 explains the $t$-statistic, the count of trials and the shrinkage.

## Answers to the listed variants

1. **Different correlations:** The table in Concept 10 gives the standard deviation for all five values.
2. **Different weights:** Concept 12 gives the weights with the lowest variance and the weights with the best ratio.
3. **Different horizons:** With the same 1.5% daily volatility, a 1-second return has a standard deviation of about 1 bp. That is about one tick for a $100 stock, so the target is discrete. I would model queue events and the direction of the next price change, and latency would decide which features I can use. A 21-day month has a standard deviation of about 687 bp and a drift of about 83 bp. One stock gives only 12 separate monthly labels a year. I would rely on slow factors, a wide cross-section, long history and very simple models. Cost matters less per trade, but regime change matters more.
4. **Volatility target:** The last answer in Concept 8 gives a volatility model for each horizon.

## Rapid-fire

1. **What is the return of the 50/50 mix?** It is 1.5% for every correlation.
2. **What is its standard deviation at $\rho=0$?** It is $\sqrt{1.25}\approx1.12\%$.
3. **What is it at $\rho=1$?** It is 1.5%, the plain average.
4. **What is it at $\rho=-1$?** It is 0.5%, because the weights do not match the risks.
5. **Which weights remove all risk at $\rho=-1$?** Two thirds in A and one third in B remove it.
6. **Does the portfolio mean need independence?** No, expectation is linear.
7. **Does the variance formula need normal returns?** No, it needs only finite variances and the covariance.
8. **Is zero correlation the same as independence?** No, dependence in the tails can remain.
9. **What is the covariance of A and B in percent squared?** It is $2\rho$.
10. **What is the beta of B on A?** It is $\rho\sigma_B/\sigma_A=2\rho$.
11. **How many trading minutes are in 5 days?** There are 1,950, and the square root is about 44.
12. **How do you scale 1.5% daily volatility to 5 days?** Multiply by $\sqrt5$ to get about 3.35%.
13. **Which price do you use for a 1-minute label?** Use the mid price, measured after a realistic delay.
14. **What sign does bid-ask bounce give to lag-one autocorrelation?** It gives a negative sign.
15. **What is a sensible baseline forecast at 1 minute?** Zero is the baseline to beat.
16. **Why remove market returns at 5 days?** They add shared noise that hides the stock-specific signal.
17. **What does a random split do to overlapping labels?** It leaks test information into training.
18. **What does a variance ratio below 1 suggest?** It suggests mean reversion or bounce.
19. **Which is easier to predict, return or volatility?** Volatility is easier because it clusters.
20. **What limits diversification across many assets?** With equal volatility $\sigma$ and average correlation $\bar\rho\ge0$, equal-weight variance cannot fall below $\bar\rho\sigma^2$.
21. **What does a very high 5-day $R^2$ suggest?** It suggests leakage until proven otherwise.
22. **Which three questions go to sales first?** Ask for the correlation, the period and the origin of the figures.

## How a strong candidate sounds

- They ask for the correlation before they compute, and they still give the formula at once.
- They state the zero-correlation number as an assumption and not as the answer.
- They connect horizon to cost and sample size, and they do not stop at a list of models.
- They keep each answer under two minutes and offer the next layer of detail.
