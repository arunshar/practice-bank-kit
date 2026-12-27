# n035: Show, explain and fix sample-wise double descent

- **Kind:** ml-fundamentals
- **Topic:** classical ML and the bias-variance trade-off
- **Roles:** Research Engineer and Research Scientist
- **Level:** The source gives no level.
- **Round:** take-home for the mechanistic interpretability team, 240 minutes, followed by a live discussion
- **Reported month:** The source shows no month.
- **Mentions:** 1 related discussion, marked as a single report
- **Difficulty:** untagged
- **Source:** a reported Anthropic interview (2026)

## Problem

You get a take-home of about four hours. It has three technical parts and one delivery part.

1. **Show it:** Design and run an experiment on a small model in which adding training samples makes the test error worse for a while, and then better again. This is double descent along the sample axis.
2. **Explain it:** Use theory to say why the error rises and then falls. The explanation should predict what your plot shows.
3. **Fix it:** Propose a remedy that removes the rise.
4. **Deliver it:** Hand in a slide deck or a notebook, and then defend the work in a live discussion.

The report names linear regression among its topics, so a linear model is a natural choice of small model.

## Examples

The source gives no example. The table below is study data from `experiment.py` in this folder, so you can check your own run against it. The setup is $d = 100$ Gaussian features, $\|\beta\|^2 = 1$, noise variance $0.25$ and 300 trials. Each entry is the median excess test risk.

| Samples $n$ | 20 | 50 | 80 | 95 | 100 | 105 | 120 | 200 | 400 |
|---|---|---|---|---|---|---|---|---|---|
| Unregularized least squares | 0.871 | 0.738 | 1.168 | 4.160 | 49.662 | 4.362 | 1.268 | 0.247 | 0.082 |

## Constraints

- The time limit is 240 minutes for the take-home. The source does not give the length of the live discussion.
- The model must be small.
- The explanation must rest on theory, so a plot alone is not enough.
- The result is a slide deck or a notebook.

## Variants

The source shows no variants. These three are practice variants written for this bank:

- **Nonlinear model:** Repeat the experiment with a frozen random ReLU layer and a trained linear readout.
- **Other axes:** Show the same peak while the model width changes and the sample count stays fixed.
- **Interpretability model:** Train a small ReLU autoencoder on sparse features with growing dataset sizes. Look at what the hidden layer stores on each side of the peak.

## Follow-ups

The source says only that a live discussion follows. These are likely questions, written for this bank:

1. Why is the peak at $n = d$ and not somewhere else?
2. Does the peak need label noise?
3. Which term in the error blows up, bias or variance?
4. Why does more data hurt when the model class stays the same?
5. Why does your fix remove the peak, and how do you set its strength without the true noise level?
6. Can you prove that your fixed method never gets worse with more data?
7. Which experiments would show that your explanation is causal?
8. Does the story carry over to neural networks and to language models?
9. Why would an interpretability team care about this effect?
10. What would you do with four more hours?

## Assumptions

- **Meaning of the axis:** The source says "sample-aspect". I read it as sample-wise double descent, where the sample count changes and the model stays fixed.
- **Model:** I choose linear regression with $d = 100$ features, because the topic tags include linear regression and exact theory exists.
- **Data:** I choose $x \sim \mathcal{N}(0, I_d)$ and $y = x^\top \beta + \varepsilon$ with noise variance $\sigma^2$.
- **Estimator below $n = d$:** Many solutions fit the data there. I choose the one with the smallest norm, which gradient descent from zero also finds.
- **Metric:** I report excess risk, which is the test error minus the noise floor $\sigma^2$. For this data it equals $\|\hat\beta - \beta\|^2$ exactly.
- **Averages:** I report medians over trials, because the mean is infinite at $n = d$.
- **Fix:** The source does not name an expected fix. `answer.md` states the one that I chose and compares it with others.
- **AI tools:** The source gives no AI rule for this take-home. I assume that AI tools are not allowed until the recruiter says otherwise in writing.
- **Deliverable:** I choose a notebook with about six short slides that hold the main figures.
