# n035: Show, explain and fix sample-wise double descent

- **Kind:** ml-fundamentals
- **Topic:** classical ML and the bias-variance trade-off
- **Roles:** Research Engineer and Research Scientist
- **Level:** The source gives no level.
- **Round:** take-home for the mechanistic interpretability team, 240 minutes, followed by a live review. It takes the place of a coding round. Hiring for this team runs apart from the standard loop.
- **Reported month:** Apr 2026 (last asked)
- **Mentions:** 1 related discussion. The frequency label is "single report".
- **Difficulty:** hard
- **Source:** a reported Anthropic interview (Apr 2026)

## Problem

You get a take-home of four hours. You design the whole experiment yourself, and that includes three choices: the model class, the axis along which the data grows, and the metric.

1. **Show it:** Run an experiment on a small model in which adding training samples makes the test error worse for a while, and then better again. This is double descent along the sample axis. The curve must be easy to see.
2. **Explain it:** Use theory to say why the test error jumps near the point where the model can just fit the training set, and why it falls again after that point. Your theory should predict the plot before you run it.
3. **Fix it:** Propose a remedy that removes the rise.
4. **Deliver it:** Prepare slides, present them in a live session, and defend the work there. One line of the report also accepts a notebook.

**What the report says about the format:** Only one detailed report exists. The report expects the phenomenon to change over time, so treat this question as a template. The four parts are the stable piece: reproduce an effect, explain it, fix it and present it.

## Examples

The source gives no numbers. It describes only the shape: the test error peaks where the number of parameters is about equal to the number of samples. The table below is study data from `experiment.py` in this folder, so you can check your own run against it. The setup is $d = 100$ Gaussian features, $\|\beta\|^2 = 1$, noise variance $0.25$ and 300 trials. Each entry is the median excess test risk.

| Samples $n$ | 20 | 50 | 80 | 95 | 100 | 105 | 120 | 200 | 400 |
|---|---|---|---|---|---|---|---|---|---|
| The plain linear model | 0.871 | 0.738 | 1.168 | 4.160 | 49.662 | 4.362 | 1.268 | 0.247 | 0.082 |

## Constraints

- The time limit is 240 minutes for the take-home. The source does not give the length of the live review.
- The model must be small.
- The explanation must rest on theory, so a plot alone is not enough.
- The live review uses a slide deck.

## Variants

The source describes one variant, and it is open: another phenomenon may take the place of double descent. Practice the same four parts on an effect that you choose yourself. These three are practice variants written for this bank:

- **Nonlinear model:** Repeat the experiment with a frozen random ReLU layer and a trained linear readout.
- **Other axes:** Show the same peak while the model width changes and the sample count stays fixed.
- **Interpretability model:** Train a small ReLU autoencoder on sparse features with growing dataset sizes. Look at what the hidden layer stores on each side of the peak.

## Follow-ups

The source names one question, which is number 1. The others are likely questions for the live review, written for this bank:

1. What makes the test error jump when the model can only just fit the training data, and why does more data bring it down again? Why is the peak at $n = d$ and not somewhere else?
2. Does the peak need label noise?
3. Which term in the error blows up, bias or variance?
4. Why does more data hurt when the model class stays the same?
5. Why does your fix remove the peak, and how would you tune it when you do not know the noise level?
6. Can you prove that your fixed method never gets worse with more data?
7. Which experiments would show that your explanation is causal?
8. Does the story carry over to neural networks and to language models?
9. Why would an interpretability team care about this effect?
10. What would you do with four more hours?
11. How did you choose the model class, the scaling axis and the metric?
12. What does your theory say when the features are not Gaussian?

## Assumptions

- **Meaning of the axis:** The source says "sample-aspect". I read it as sample-wise double descent, where the sample count changes and the model stays fixed.
- **Model:** The source leaves the model class open. The table above uses a linear model with $d = 100$ features, so that you have numbers to compare with. You may choose another model. `answer.md` says which approach the source reports as successful.
- **Data:** The table uses $x \sim \mathcal{N}(0, I_d)$ and $y = x^\top \beta + \varepsilon$ with noise variance $\sigma^2$.
- **Estimator below $n = d$:** Many solutions fit the data there. The table uses the one with the smallest norm, which gradient descent from zero also finds.
- **Metric:** I report excess risk, which is the test error minus the noise floor $\sigma^2$. For this data it equals $\|\hat\beta - \beta\|^2$ exactly.
- **Averages:** I report medians over trials, because the mean is infinite at $n = d$.
- **Fix:** The source calls one remedy the textbook fix and says that the candidate chose it. `answer.md` names it, tests it and compares it with others.
- **AI tools:** The source gives no AI rule for this take-home. I assume that AI tools are not allowed until the recruiter says otherwise in writing.
- **Deliverable:** I choose about six short slides with the main figures, and a notebook behind them that reproduces every figure.
