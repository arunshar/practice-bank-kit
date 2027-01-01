# n035 answer bank: sample-wise double descent

Every measured number below comes from `experiment.py`, which writes `metrics.json`. The setup has $d = 100$, $\|\beta\|^2 = 1$, $\sigma^2 = 0.25$, 300 trials and seed 0. The ReLU runs in Concept 10 use 100 trials and 1,000 test points per trial. The spectrum runs in Concept 13 use $d = 400$ and 20 trials. The paper names are recalled from general knowledge, so check each citation before you put it on a slide.

**What the source reports:** One candidate succeeded with linear regression, a growing training set and an analysis from random matrix theory. The candidate chose ridge regularization as the fix, and the source calls it the textbook remedy. This answer follows the same path. It adds the ablations, the tuning rule and the limits.

## The 60-second answer

I fix a linear model with $d$ features and grow the sample count $n$. The test error of unregularized least squares falls, then climbs to a sharp peak at $n = d$, then falls again. At the peak the data matrix is nearly singular. The fit must still match every noisy label, so it divides the noise by a singular value close to zero. The resulting weights are huge, and the variance blows up. Ridge regression caps that division. With a tuned strength the peak disappears, and more data helps at every sample count.

## Plan for the four hours

| Time | Work | Output |
|---|---|---|
| 0:00 to 0:20 | Write the question, the metric and the predictions from theory | A list of claims to test |
| 0:20 to 1:10 | Build the sweep and overlay the exact theory curve | Figure 1 |
| 1:10 to 1:50 | Split bias from variance, plot the smallest singular value, run the ablations | Figure 2 |
| 1:50 to 2:30 | Add ridge at fixed, optimal and cross-validated strengths | Figure 3 |
| 2:30 to 3:10 | Repeat on random ReLU features | Figure 4 |
| 3:10 to 4:00 | Write the slides, list the limits, rerun everything from a clean start | Slide deck, with the notebook behind it |

**Priority:** If time runs short, cut the ReLU section first. The three required parts must be finished.

## Main results

The table shows the median excess risk.

| $n$ | 20 | 50 | 80 | 95 | 100 | 105 | 120 | 200 | 400 |
|---|---|---|---|---|---|---|---|---|---|
| Minimum norm, noisy labels | 0.871 | 0.738 | 1.168 | 4.160 | 49.662 | 4.362 | 1.268 | 0.247 | 0.082 |
| Minimum norm, clean labels | 0.808 | 0.500 | 0.196 | 0.043 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| Small singular values dropped | 0.871 | 0.737 | 0.658 | 0.607 | 0.593 | 0.574 | 0.520 | 0.247 | 0.082 |
| Weak ridge, $\lambda = 1$ | 0.868 | 0.725 | 0.864 | 1.103 | 1.140 | 1.077 | 0.826 | 0.239 | 0.081 |
| Optimal ridge, $\lambda = 25$ | 0.853 | 0.644 | 0.472 | 0.404 | 0.383 | 0.359 | 0.319 | 0.170 | 0.075 |
| Ridge tuned by leave-one-out | 0.884 | 0.679 | 0.509 | 0.432 | 0.412 | 0.386 | 0.332 | 0.176 | 0.075 |
| Smallest singular value | 5.869 | 3.171 | 1.198 | 0.338 | 0.050 | 0.350 | 1.082 | 4.324 | 10.213 |

**Reading:** Unregularized least squares is far better with 50 samples than with 100. The error peaks exactly where the smallest singular value is lowest. Optimal ridge falls at every step.

## Concept 1: What double descent is

**One breath:** Test error falls, rises to a peak where the model can just barely fit the training set, and falls again beyond that point. The peak appears along the sample axis, the model-size axis and the training-time axis.

**Math:** The control variable in the linear case is the ratio

$$
\gamma = \frac{d}{n},
$$

and the peak sits at the interpolation threshold $\gamma = 1$.

**Intuition:** With few samples, many solutions fit, and we can pick a small one. With many samples, the noise averages out. In the middle, only one solution fits, and it has to bend around every noisy label.

**Next follow-up:** Does this contradict the bias-variance tradeoff? No, the decomposition of the error still holds. Parameter count is simply a poor measure of complexity past the threshold, because the minimum-norm rule keeps the chosen solution small.

## Concept 2: The estimator on both sides of the threshold

**One breath:** I use the pseudoinverse everywhere. It gives ordinary least squares when $n \ge d$ and the smallest-norm interpolator when $n < d$.

**Math:** Write $X = U S V^\top$ with singular values $s_i$. Then

$$
\hat\beta = X^{+} y = \sum_{i=1}^{\min(n,d)} \frac{u_i^\top y}{s_i} \, v_i .
$$

**Intuition:** The fit divides each label component by a singular value. A direction that the data barely covers has a small $s_i$, so any noise in it is magnified.

**Next follow-up:** Why is minimum norm a fair choice? Gradient descent on squared loss from zero only moves inside the row space of $X$. It therefore converges to this same solution, with no explicit penalty.

## Concept 3: Why the error peaks

**One breath:** The variance equals the noise times the sum of $1/s_i^2$, and the smallest singular value is almost zero when $n = d$.

**Math:** Let $P = X^{+}X$ be the projection onto the row space. Since $\hat\beta - \beta = -(I-P)\beta + X^{+}\varepsilon$ and $x$ has identity covariance,

$$
\mathbb{E}_\varepsilon \|\hat\beta - \beta\|^2
= \underbrace{\|(I-P)\beta\|^2}_{\text{bias}} + \underbrace{\sigma^2 \sum_i \frac{1}{s_i^2}}_{\text{variance}} .
$$

For Gaussian $X$, the inverse Wishart mean gives the exact average:

$$
\mathbb{E}\,R(n) =
\begin{cases}
\|\beta\|^2 \left(1 - \dfrac{n}{d}\right) + \sigma^2 \dfrac{n}{d - n - 1}, & n < d - 1, \\[2ex]
\sigma^2 \dfrac{d}{n - d - 1}, & n > d + 1.
\end{cases}
$$

The mean is infinite when $|n - d| \le 1$. Concept 13 derives the same shape from random matrix theory, without the Gaussian assumption.

**Check:** At $n = 50$ the formula gives 0.755, and the run gives a mean of 0.750. At $n = 95$ both are about 5.99. At $n = 120$ the formula gives 1.316, and the run gives 1.363.

**Intuition:** Each new sample below the threshold adds a constraint. The bias falls because the row space grows. The variance rises because the new row is nearly a combination of the old ones once $n$ is close to $d$, so matching its noisy label needs a large weight change.

**Next follow-up:** Where does the error start to rise? Setting the derivative of the first branch to zero gives

$$
(d - 1 - n)^2 = \frac{\sigma^2 d (d-1)}{\|\beta\|^2} .
$$

Here that means $n \approx 49$, which matches the low value seen at $n = 50$. If $\|\beta\|^2 / \sigma^2$ is below about 1, the first descent does not exist, and the error rises from the start.

## Concept 4: The role of noise

**One breath:** In this well-specified isotropic setup the peak needs label noise. With clean labels the variance term is zero, and the error only falls.

**Math:** With $\sigma^2 = 0$, the mean risk is $\|\beta\|^2 (1 - n/d)$ up to $n = d$, and it is zero after that.

**Intuition:** A near-singular matrix is harmless when the labels agree perfectly with a linear rule. It is harmful when the labels hold something that the model cannot explain.

**Next follow-up:** So is clean data safe? Not in general. If the true function has parts outside the model class, those parts act like noise. A noiseless but misspecified problem can still show a peak.

## Concept 5: Evidence that the explanation is causal

**One breath:** The theory names three ingredients, so I remove them one at a time and check that the peak goes away.

1. **Remove the noise:** The clean-label row in the table has no peak.
2. **Remove the small singular values:** I drop directions with $s_i < 0.3\sqrt{d}$. The error at $n = 100$ falls from 49.662 to 0.593.
3. **Remove the test component:** If the test inputs have no weight along the weak directions, the bad weights are never used. For linear prediction this has the same effect on the variance as the second ablation, so I did not run it separately.

**Intuition:** All three must be present at once. The training data must have a weak direction, the labels must carry an unexplained part along it, and the test data must use it.

**Next follow-up:** Is matching the theory curve not enough? It is strong evidence here, because the formula has no fitted constants. The ablations still matter, because they carry over to models that have no closed form.

## Concept 6: The fix, tuned ridge

**One breath:** Ridge adds $\lambda \|\beta\|^2$ to the loss. It replaces $1/s_i$ with a bounded factor, so no direction can blow up.

**Math:**

$$
\hat\beta_\lambda = \sum_i \frac{s_i}{s_i^2 + \lambda} (u_i^\top y)\, v_i,
\qquad
\frac{s}{s^2 + \lambda} \le \frac{1}{2\sqrt{\lambda}} .
$$

For isotropic features the best strength is

$$
\lambda^\star = \frac{d\,\sigma^2}{\|\beta\|^2} ,
$$

which is 25 in this setup.

**Intuition:** Strong directions with $s_i^2 \gg \lambda$ are left alone. Weak directions with $s_i^2 \ll \lambda$ are shrunk toward zero, because the data says little about them.

**Next follow-up:** Will any ridge do? No. With $\lambda = 1$ the peak is much lower, but a bump of 1.140 remains at $n = 100$. The penalty must be matched to the noise.

## Concept 7: Why optimal ridge is monotone in the sample count

**One breath:** Optimal ridge is the Bayesian posterior mean, and an extra observation can never increase the posterior covariance.

**Math:** Put the prior $\beta \sim \mathcal{N}(0, \tfrac{\|\beta\|^2}{d} I)$ on the weights. The average risk of the posterior mean is

$$
R(n) = \mathbb{E}\,\mathrm{tr}\left(\frac{X^\top X}{\sigma^2} + \frac{d}{\|\beta\|^2} I\right)^{-1} .
$$

A new row adds $x x^\top / \sigma^2 \succeq 0$ inside the inverse. Because $A \succeq B \succ 0$ implies $A^{-1} \preceq B^{-1}$, the trace cannot grow.

**From the average to a fixed $\beta$:** Gaussian isotropic features look the same after any rotation, so the risk depends only on $\|\beta\|$. The mean risk of ridge at a fixed $\lambda$ is linear in $\|\beta\|^2$. The prior average therefore equals the risk at a fixed $\beta$ whose squared norm is the prior mean.

**Intuition:** A learner that weighs evidence correctly can always ignore a new sample, so the sample cannot hurt on average.

**Next follow-up:** Does this hold for every data distribution? The average over a matching prior is always monotone. For one fixed $\beta$ and non-isotropic features, a single tuned $\lambda$ does not carry this guarantee.

## Concept 8: Choosing the strength without the true noise

**One breath:** I use leave-one-out cross-validation, which has a closed form for ridge and needs one SVD per dataset.

**Math:** With the smoother $H_\lambda = X (X^\top X + \lambda I)^{-1} X^\top$,

$$
\mathrm{LOO}(\lambda) = \frac{1}{n} \sum_{i=1}^{n} \left( \frac{y_i - \hat y_i}{1 - (H_\lambda)_{ii}} \right)^2 .
$$

**Intuition:** The denominator corrects for how much each point pulls the fit toward itself.

**Limit to state:** The median curve is smooth and close to optimal. The mean curve is not perfectly monotone. It is 0.522 at $n = 80$ and 0.564 at $n = 100$, while optimal ridge has a mean of 0.391 there.

**Cause:** A few trials select a very small $\lambda$, so they behave like the unregularized fit. I counted the trials with $\lambda \le 1$ and took the mean of the others.

| $n$ | 20 | 50 | 80 | 90 | 95 | 100 | 105 | 110 | 120 |
|---|---|---|---|---|---|---|---|---|---|
| Share of trials with $\lambda \le 1$ | 0.480 | 0.257 | 0.050 | 0.073 | 0.047 | 0.047 | 0.023 | 0.003 | 0.000 |
| Mean risk, all trials | 0.884 | 0.682 | 0.522 | 0.525 | 0.495 | 0.564 | 0.499 | 0.384 | 0.339 |
| Mean risk, other trials | 0.902 | 0.673 | 0.506 | 0.463 | 0.438 | 0.416 | 0.400 | 0.382 | 0.339 |

Without those trials the mean falls at every step. Below the peak a small $\lambda$ is less harmful, because the smallest singular value is still large there.

**Next follow-up:** How would you make the selection safer? I would restrict the grid to a sensible lower bound, choose the largest $\lambda$ within one standard error of the best, or average over repeated folds.

## Concept 9: Other fixes

| Fix | Why it works | Cost |
|---|---|---|
| Early stopping | Gradient descent applies the filter $1 - (1 - \eta s_i^2)^t$, so weak directions stay near zero. It acts like ridge with $\lambda \approx 1/(\eta t)$. | The stopping time needs validation data. |
| Truncated SVD | It removes the weak directions completely. | The cutoff needs tuning, and it was worse than ridge here. |
| Averaging over subsamples | Each member sits away from the threshold, and averaging cuts the variance. | It trains several models. |
| A much wider model | It moves the ratio away from 1. | It needs more compute, and the peak only moves to a larger $n$. |
| More data | It moves past the peak. | Data is costly, and a small addition can make things worse. |
| Cleaner labels | They shrink $\sigma^2$, which scales the whole peak. | Relabeling is expensive. |

**One breath:** Every fix either limits the weak directions, shrinks the noise, or moves away from the threshold.

**Next follow-up:** Could you throw data away? For unregularized least squares it works, since $n = 50$ beats $n = 100$ in the table. It is a good demonstration and a poor remedy, because tuned ridge at $n = 100$ beats both.

## Concept 10: Beyond the linear model

**One breath:** I froze a random ReLU layer of width 100 on 20 inputs and trained the readout. The peak appears at $n = 100$, which is the width and not the input dimension.

| $n$, median excess risk | 20 | 50 | 80 | 100 | 120 | 200 | 400 |
|---|---|---|---|---|---|---|---|
| Minimum norm | 0.637 | 0.679 | 1.732 | 96.796 | 1.796 | 0.387 | 0.165 |
| Ridge tuned by leave-one-out | 0.669 | 0.324 | 0.232 | 0.200 | 0.178 | 0.140 | 0.110 |

**Math:** The readout is linear in $\phi(x) = \max(0, W^\top x)$, so the same formula applies with the singular values of the feature matrix.

**Intuition:** The threshold counts trained parameters that the fit can use.

**Next follow-up:** What about a fully trained network? The threshold is then the sample count at which the training procedure can just reach near-zero training error. This is an effective capacity, and it depends on the optimizer, the training time and the label noise. It has to be measured, because parameter count does not give it.

## Concept 11: The link to interpretability

**One breath:** Double descent can mark a change in what a network stores. In a toy autoencoder, a small dataset leads the model to memorize single examples, and a large one leads it to learn general features.

**Math:** The toy model is $\hat x = \mathrm{ReLU}(W^\top W x + b)$ with sparse $x$ and fewer hidden units than features. One can compare the hidden directions of training examples, $W x_i$, with the hidden directions of features, $W_j$.

**Intuition:** At small $n$ it is cheap to give each training example its own direction. At large $n$ that is impossible, so the model gives directions to features. The test loss is worst between the two regimes.

**Source to check:** This is my recollection of Anthropic's "Superposition, Memorization, and Double Descent" (2023). Read it before the discussion, because this team is likely to know it well.

**Next follow-up:** How does this connect to your linear result? Both have a point where the model has just enough capacity to store the training set. The linear theory explains the variance at that point. It does not explain which features the network learns, so I would present the link as an analogy and test it separately.

## Concept 12: Experimental design choices

**One breath:** The task leaves the model class, the scaling axis and the metric to me. I fix the model, nest the datasets, share the draws between methods, and compare with exact theory.

- **Model class:** I want the smallest model that shows the effect and has a theory. Linear regression has a closed-form solution, so there is no optimizer, learning rate or stopping time to blame for the peak. The cost is that it says little about learned features, and the ReLU run covers part of that gap.
- **Scaling axis:** I grow the sample count $n$ and hold $d$ fixed, because the task names that axis. Growing $d$ at a fixed $n$ moves the same ratio $d/n$, but it also changes the model and the target.
- **Metric:** I use squared error on fresh inputs, because the theory predicts it directly. Training error is 0 for every $n \le d$, so it cannot show the peak. For $x \sim \mathcal{N}(0, I)$ the excess risk is $\|\hat\beta - \beta\|^2$, so no test set is needed and there is no test sampling error.
- **Median and mean:** The mean at $n = 100$ came out near 419,000 in this run. That number is meaningless, because the true mean is infinite. I plot the median with quantile bands on a log axis.
- **Grid:** I place more points close to $n = d$, because a coarse grid can miss the peak.
- **Pairing:** Every method sees the same data in a trial, so differences between methods are less noisy.

**Next follow-up:** Why is the mean infinite at $n = d$? The smallest singular value of a square Gaussian matrix has positive density at zero, and $\int_0 s^{-2}\,ds$ diverges.

## Concept 13: The random matrix theory view

**One breath:** Random matrix theory predicts all the eigenvalues of $X^\top X / n$ from the single ratio $\gamma = d/n$. At $\gamma = 1$ the lower edge of that range reaches zero, and the variance of least squares goes to infinity.

**Math:** Let the entries of $X$ be independent with mean 0, variance 1 and a finite fourth moment. Let $n$ and $d$ grow with $d/n \to \gamma$. The Marchenko-Pastur law says that the nonzero eigenvalues of $X^\top X / n$ fill the interval

$$
\big[(1 - \sqrt\gamma)^2,\ (1 + \sqrt\gamma)^2\big].
$$

The variance of the minimum-norm fit is $\frac{\sigma^2}{n}\sum_i 1/\mu_i$, where $\mu_i$ are those eigenvalues. Averaging $1/\mu$ over the law gives the limits

$$
\text{variance} \to
\begin{cases}
\sigma^2 \dfrac{\gamma}{1 - \gamma}, & \gamma < 1, \\[2ex]
\sigma^2 \dfrac{1}{\gamma - 1}, & \gamma > 1,
\end{cases}
\qquad
\text{bias} \to
\begin{cases}
0, & \gamma < 1, \\[1ex]
\|\beta\|^2 \left(1 - \dfrac{1}{\gamma}\right), & \gamma > 1.
\end{cases}
$$

**Ridge:** Write the penalty as $n\lambda\|\beta\|^2$. The tool is the average $m(\lambda) = \frac{1}{d}\mathbb{E}\,\mathrm{tr}(X^\top X/n + \lambda I)^{-1}$. In the limit it solves the quadratic equation

$$
\gamma\lambda\, m^2 + (1 - \gamma + \lambda)\, m - 1 = 0 .
$$

At the best strength $\lambda^\star = \gamma\sigma^2/\|\beta\|^2$, the risk of ridge is $\sigma^2\gamma\, m(\lambda^\star)$. This value is finite at $\gamma = 1$. There, $m$ grows only like $1/\sqrt\lambda$ as $\lambda$ goes to 0, so any fixed positive $\lambda$ removes the infinity.

**Check of the spectrum:** The run uses $d = 400$.

| $n$ | $\gamma$ | Smallest eigenvalue, run and edge | Largest eigenvalue, run and edge | $\frac1n\sum_i 1/\mu_i$, run and limit |
|---|---|---|---|---|
| 800 | 0.5 | 0.090 and 0.086 | 2.878 and 2.914 | 1.001 and 1.000 |
| 500 | 0.8 | 0.012 and 0.011 | 3.536 and 3.589 | 4.051 and 4.000 |
| 320 | 1.25 | 0.015 and 0.014 | 4.393 and 4.486 | 4.063 and 4.000 |
| 200 | 2 | 0.185 and 0.172 | 5.705 and 5.828 | 1.002 and 1.000 |

**Check of the ridge risk:** The main setup has $d = 100$, so it is a finite test of the limit formula. The formula gives 0.640 at $n = 50$, 0.390 at $n = 100$ and 0.175 at $n = 200$. The mean over 300 trials is 0.644, 0.391 and 0.174.

**Intuition:** The data has the same variance in every direction, but a finite sample does not show that. When $n$ is close to $d$, the sample covariance has directions with almost no spread. Least squares reads those directions as certain and divides by almost zero.

**Next follow-up:** What does this add to the exact Gaussian formula? The limit does not depend on the exact distribution of the entries, so it also covers features such as random signs. The exact formula holds at finite $n$, but only for Gaussian data. For features with a general covariance matrix, the same method gives an equation that has to be solved numerically.

**Primers to read:** I recall three papers on this exact topic. Hastie, Montanari, Rosset and Tibshirani wrote "Surprises in High-Dimensional Ridgeless Least Squares Interpolation". Nakkiran wrote "More Data Can Hurt for Linear Regression: Sample-wise Double Descent". Nakkiran, Venkat, Kakade and Ma wrote "Optimal Regularization Can Mitigate Double Descent". Check the titles and the formulas before you cite them.

## If the phenomenon changes

The source expects the topic to change, so practice the format as well as this example.

| Step | Question to answer | Double descent example |
|---|---|---|
| Define | What plot would convince a skeptic that the effect exists? | Test error against $n$, with a clear peak |
| Shrink | What is the smallest model that shows it? | Linear regression with $d = 100$ |
| Predict | What does the theory say before the run? | A peak at $n = d$, and its height on both sides |
| Cause | Which ingredient can I remove so that the effect goes away? | The label noise, or the small singular values |
| Fix | What change follows from the cause? | A penalty that limits the small directions |
| Bound | Where does the claim stop? | Trained networks and other feature distributions |

**Practice before the interview:** Read one primer on random matrix theory for linear regression with more features than samples. Then run the experiment once from a blank notebook, plot the peak on synthetic data, and add the ridge curve that smooths it.

## Slide outline

1. State the claim: more data can hurt an unregularized model, and tuned ridge prevents it.
2. Show Figure 1, the sweep with the exact theory curve on top.
3. Show the decomposition, the smallest singular value and the ablations.
4. Show Figure 3, ridge at weak, optimal and cross-validated strengths, with the short monotonicity proof.
5. Show the ReLU feature result and the point where the linear theory stops.
6. List the limits and the next experiments.

The live review is built around the deck, so each slide needs one claim in its title and one figure or formula that supports it. Keep the notebook open for questions about the code.

## Answers to the remaining follow-ups

- **Why is the peak at $n = d$?** The number of constraints equals the number of free weights there. The smallest singular value of a Gaussian matrix is about $|\sqrt{n} - \sqrt{d}|$, and it drops to the order of $1/\sqrt{d}$ at equality.
- **Why does more data hurt?** The data is not the problem. The estimator treats every noisy label as exact, and near the threshold this rule is most expensive.
- **What about language models?** I would not claim a sample-wise peak without a measurement. Large models usually train with early stopping, weight decay and far from exact fitting, and all of these soften a peak.
- **How did I choose the model, the axis and the metric?** The task fixes only the effect. I took the smallest model with an exact theory, the axis that the task names, and a metric that the theory predicts. Concept 12 gives the cost of each choice.
- **What if the features are not Gaussian?** The limit in Concept 13 needs independent entries with variance 1 and a finite fourth moment, and it does not need a bell curve. Correlated features change the curve, but the smallest singular value still falls toward zero near $n = d$, so I expect the peak to stay there. I have not run that case.
- **What would four more hours add?** I would train a small network end to end with label noise, run the toy autoencoder, test non-isotropic features, and repeat the sweep with a lower bound on the $\lambda$ grid.

## Common mistakes

- The candidate changes the model size and calls it sample-wise double descent.
- The solver adds a hidden cutoff for small singular values, which removes the peak. Check the `rcond` setting.
- The plot shows a mean with a few trials, so the height of the peak is random.
- The candidate says "overfitting" and never names the variance term or the singular values.
- The fix is a ridge strength tuned on the test set.

## Rapid fire

1. **Where is the peak in linear regression?** It is at $n = d$, where the model can just fit the data.
2. **Which term causes it?** The variance term $\sigma^2 \sum_i 1/s_i^2$ causes it.
3. **What does the bias do below the threshold?** It falls linearly as $\|\beta\|^2(1 - n/d)$.
4. **What is the bias above the threshold?** It is zero for a well-specified model.
5. **What is the excess risk of least squares for large $n$?** It is about $\sigma^2 d / n$.
6. **What are the three axes of double descent?** They are samples, model size and training time.
7. **Does the peak need label noise?** It does in the well-specified isotropic case. Misspecification can play the same role.
8. **Which solution does gradient descent from zero find when $n < d$?** It finds the minimum-norm interpolator.
9. **What does ridge do to $1/s$?** It replaces it with $s/(s^2 + \lambda)$, which is at most $1/(2\sqrt\lambda)$.
10. **What is the optimal strength for isotropic features?** It is $\lambda^\star = d\sigma^2/\|\beta\|^2$ for the summed squared loss.
11. **What if the loss is averaged over $n$?** Then the best strength is $\lambda^\star / n$.
12. **What is the Bayesian reading of ridge?** It is the posterior mean under a Gaussian prior with variance $\sigma^2/\lambda$.
13. **Is the training error informative at the peak?** It is not, because it is zero for every $n \le d$.
14. **How does doubling the noise variance change the peak?** It doubles the variance term at every $n$.
15. **How do you compute leave-one-out error cheaply?** Divide each residual by $1 - H_{ii}$ and reuse one SVD.
16. **What happens to the peak if $d$ doubles?** It moves to twice as many samples.
17. **How is early stopping related to ridge?** Both shrink weak directions, with $\lambda \approx 1/(\eta t)$.
18. **What is benign overfitting?** It is interpolation of noisy labels with little harm to test error. It needs many weak directions that absorb the noise.
19. **Would dropout help?** It can. In linear regression, dropout on the inputs acts on average like a scaled ridge penalty.
20. **What is the one-line lesson?** In this setup, more data is safe when the regularization is tuned to the noise.
21. **What does the Marchenko-Pastur law give you?** It gives the spread of the eigenvalues of $X^\top X/n$ from the ratio $d/n$ alone.
22. **What happens to its lower edge at $d = n$?** The edge $(1 - \sqrt{\gamma})^2$ is 0 there.
23. **What did the source report as the fix?** It reported ridge regularization.
