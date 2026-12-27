# c072: Answer bank

## The 60-second answer

I model each day's score on input $i$ as $y_{id} = t_i + e_{id}$. The signal $t_i$ has variance $\tau^2$, and the daily noise has variance $\sigma^2$. The correlation between two days is then $\tau^2/(\tau^2+\sigma^2) = 0.95$, so $\sigma^2/\tau^2 = 1/19$. Averaging $N$ days divides the noise variance by $N$. Two separate $N$-day averages therefore have correlation

$$
\rho_N = \frac{\tau^2}{\tau^2+\sigma^2/N} = \frac{1}{1+\frac{1}{19N}} .
$$

Setting $\rho_N \ge 0.99$ gives $N \ge 99/19 \approx 5.21$. **I need 6 days.** At 5 days the value is 0.9896, and at 6 days it is 0.9913.

If the interviewer means the correlation of one average with the true signal, the answer is 3 days. I would ask which one is meant before I compute.

## Assumptions behind this answer

- **Noise model:** Each day's score is a fixed true signal for the input plus noise. The noise has mean zero, is uncorrelated with the signal, has the same variance every day and is independent between days. The report's hint uses this model.
- **Combining rule:** To "aggregate" means to take the plain mean of the numeric labels over the days.
- **Which correlation:** The main answer compares two separate $N$-day averages, built from $2N$ days in total, and it reports $N$.
- **Reported answer:** The report gives 15.93, about 16 days, and says the interviewer confirmed it. Concept 4 shows that the report's own equation does not give this number.

## Concept 1: the signal plus noise model

**One breath:** Each run is the same hidden signal plus fresh noise, so only the signal is shared between two runs.

**Math:**

$$
\operatorname{Cov}(y_{1}, y_{2}) = \operatorname{Cov}(t+e_1,\, t+e_2) = \tau^2, \qquad \operatorname{Var}(y_d) = \tau^2+\sigma^2 .
$$

So $r = \tau^2/(\tau^2+\sigma^2)$. Test theory calls this the reliability of one measurement.

**Intuition:** Two noisy thermometers in different rooms agree only through the outdoor temperature that both rooms follow.

**Next follow-up:** What did you assume? **Answer:** The noise has mean zero, it is uncorrelated with the signal, and it is independent between days. Both days also have the same noise variance.

## Concept 2: averaging and the Spearman-Brown formula

**One breath:** The mean of $N$ independent runs keeps the signal and divides the noise variance by $N$.

**Math:**

$$
\rho_N = \frac{N r}{1+(N-1) r}, \qquad N \ge \frac{c\,(1-r)}{r\,(1-c)} .
$$

Here $c$ is the target. With $r=0.95$ and $c=0.99$, the bound is $99/19$.

**Intuition:** The signal is the same in every run. The noise partly cancels.

**Next follow-up:** Do it in your head. **Answer:** The noise to signal ratio starts near 5%. A correlation of 0.99 allows a ratio near 1%. The ratio must fall about 5.2 times, so I need 6 runs.

| $N$ | Average against average | Average against truth |
|---|---|---|
| 1 | 0.9500 | 0.9747 |
| 2 | 0.9744 | 0.9871 |
| 3 | 0.9828 | 0.9913 |
| 5 | 0.9896 | 0.9948 |
| 6 | 0.9913 | 0.9956 |

## Concept 3: which correlation is being asked

**One breath:** Three targets sound alike and have three different answers.

**Math:** Let $\rho_N$ be as above.

$$
\operatorname{corr}(\bar y_N, \bar y'_N)=\rho_N, \qquad \operatorname{corr}(\bar y_N, t)=\sqrt{\rho_N}, \qquad \operatorname{corr}(\bar y_N, y_{\text{new}})=\sqrt{\rho_N\, r} .
$$

| Target | Smallest $N$ for 0.99 |
|---|---|
| Two $N$-day averages | 6 |
| One average against the truth | 3 |
| One average against one fresh day | never, because the limit is $\sqrt{0.95} \approx 0.9747$ |

**Intuition:** A noisy partner caps the correlation, however clean your own side is.

**Next follow-up:** Why is the correlation with the truth higher than between two averages? **Answer:** The truth carries no noise, so only one side of the pair is noisy.

## Concept 4: the reported figure of 16 days

**One breath:** The report states 15.93, but its own equation does not produce that number.

**Math:** The report solves

$$
\frac{\tau^2+\sigma^2/N}{\tau^2} = \frac{1}{0.99^2} \;\Rightarrow\; N = \frac{0.99^2}{19\,(1-0.99^2)} \approx 2.59 .
$$

**Intuition:** A confirmed number from memory is weaker evidence than a derivation you can check.

**Next follow-up:** The interviewer says the answer is 16. What do you do? **Answer:** I restate my model and check $N=6$ aloud: $5.7/5.75 = 0.9913$. Then I ask which quantity or which noise structure they have in mind. I change my answer only if their model differs from mine.

## Concept 5: stability is not accuracy

**One breath:** Agreement across days measures repeatability, and a repeated mistake also agrees with itself.

**Math:** Add an error $b_i$ with variance $\beta^2$ that repeats every day and is independent of $t_i$. Then

$$
r = \frac{\tau^2+\beta^2}{\tau^2+\beta^2+\sigma^2}, \qquad \operatorname{corr}(\bar y_N, t) \to \frac{\tau}{\sqrt{\tau^2+\beta^2}} .
$$

The correlation between two averages still goes to 1. The correlation with the truth stops below 1.

**Intuition:** A scale that always reads two kilograms high is very consistent.

**Next follow-up:** How do you detect $b$? **Answer:** I compare the averages with human labels on a sample. I also vary the prompt or the model and see whether the errors move.

## Concept 6: discrete labels and majority vote

**One breath:** Averaging binary labels still follows the formula, but a majority vote does not.

**Math:** Let input $i$ have a fixed probability $p_i$ of the positive label, with independent draws. Then $p_i$ plays the role of the signal, and

$$
r = \frac{\operatorname{Var}(p_i)}{\bar p\,(1-\bar p)}, \qquad \rho_N = \frac{Nr}{1+(N-1)r} .
$$

The noise variance $p_i(1-p_i)$ differs between inputs, and only its average matters here.

A majority vote is not linear, so its result depends on how the $p_i$ are spread. Take a made-up case where half the inputs have $p_i=q$ and half have $p_i=1-q$. Then $r=(1-2q)^2=0.95$ gives $q \approx 0.0127$. The error of a 3-run majority is $3q^2-2q^3 \approx 0.00048$. The correlation between two such majorities is about 0.998.

**Intuition:** A vote removes noise very fast when most inputs are far from a coin flip.

**Next follow-up:** So is the answer 3 for majority vote? **Answer:** It is 3 in this made-up case only, and 3 is the smallest odd count above one. With many inputs near $p_i = 0.5$, the vote needs more runs. I would look at the distribution of the vote shares first.

## Concept 7: uncertainty in the measured 0.95

**One breath:** The number of days depends strongly on $r$, so I report its error bar.

**Math:** $N(r) = 99(1-r)/r$ and $dN/dr = -99/r^2 \approx -110$. A rough standard error of $r$ is $(1-r^2)/\sqrt{n}$, which is about 0.003 for $n = 1000$ inputs. That formula assumes roughly normal data, so I bootstrap over inputs for discrete labels.

| $r$ | Bound on $N$ | Days |
|---|---|---|
| 0.94 | 6.32 | 7 |
| 0.945 | 5.76 | 6 |
| 0.95 | 5.21 | 6 |
| 0.96 | 4.13 | 5 |

**Intuition:** A change of 0.01 in $r$ moves the bound by about one day.

**Next follow-up:** What would you run to be safe? **Answer:** I would plan 7 runs and verify the result on held-out runs.

## Concept 8: correlated and overlapping runs

**One breath:** Shared noise does not cancel, so it either lowers the true precision or inflates the measured agreement.

**Math:** Suppose every pair of daily errors has correlation $\gamma$. The noise variance of the mean is

$$
\sigma^2\left(\gamma + \frac{1-\gamma}{N}\right) .
$$

It never falls below $\gamma\sigma^2$. Now take two windows of $N$ days that share $N-1$ of their independent days. Then

$$
\operatorname{corr} = \frac{\tau^2+(N-1)\sigma^2/N^2}{\tau^2+\sigma^2/N} .
$$

With $r=0.95$ this already exceeds 0.99 at $N=3$, only because the windows reuse data.

**Intuition:** Copying a friend's homework raises agreement and teaches nothing new.

**Next follow-up:** How do you get an honest check? **Answer:** I compare two disjoint blocks of 6 runs. That costs 12 runs for the whole batch.

## Concept 9: cheaper ways to stabilize

**One breath:** I can read the probability directly, or I can spend extra calls only on uncertain inputs.

**Math:** The vote share $\hat p_i$ from $N$ calls has variance $p_i(1-p_i)/N$. That variance is small when $p_i$ is near 0 or 1.

**Intuition:** A clear review needs few calls, and a mixed review needs more.

**Next follow-up:** Does temperature 0 solve it? **Answer:** It removes the sampling noise, but serving systems can still vary. It also does not make the label correct. Label log probabilities, if the API gives them, estimate $p_i$ from one call.

## Rapid fire

1. **What is $\sigma^2/\tau^2$ at $r=0.95$?** It is $1/19$.
2. **What is the general bound on $N$?** It is $c(1-r)/(r(1-c))$.
3. **How many days for two averages?** I need 6.
4. **How many days against the truth?** I need 3.
5. **What is the correlation of one day with the truth?** It is $\sqrt{0.95} \approx 0.975$.
6. **By what factor does averaging cut the noise standard deviation?** It cuts it by $\sqrt{N}$.
7. **What is the name of the formula for $\rho_N$?** It is the Spearman-Brown formula.
8. **Do the days need to be calendar days?** No. They need to be independent runs of the same model and prompt.
9. **Does a constant daily offset change Pearson correlation?** No. Adding a constant to one whole vector leaves it unchanged.
10. **Does correlation show agreement in value?** No. It ignores shifts and scale, so I also report the label flip rate.
11. **What would you use for class labels with no order?** I would use Cohen's kappa or the flip rate.
12. **How would you code three sentiment classes?** I would use $-1$, $0$ and $1$, and I would say that this assumes equal spacing.
13. **Can averaging fix bias?** No. It only reduces the noise that changes between runs.
14. **Does 0.99 correlation mean 99% of labels match?** No. The two are different measures, and class balance affects the link.
15. **What if $r$ were 0.5 and the target 0.99?** The bound is 99, so I need 99 runs.
16. **What happens when the target is 1?** No finite number of runs reaches it while the noise is positive.
17. **How is this like factor research?** Averaging several noisy estimates of one signal raises the signal to noise ratio.
18. **What should you say first?** I state the noise model and ask which correlation is meant.
