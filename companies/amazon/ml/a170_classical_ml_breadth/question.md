# a170: Classical ML breadth oral questions

**Metadata:** kind ml-fundamentals | topic classical ML and the bias-variance trade-off | roles Research or Applied Scientist and MLE | level Applied Scientist, with a Senior Applied Scientist variant and an L6 Ads variant | round phone screen or onsite breadth round, 60 minutes | reported Aug 2026 and Sep 2026 (last asked 28 Sep 2026) | difficulty medium | frequency medium | mentions 7

**Source:** a reported Amazon interview (Aug 2026, Sep 2026).

## Problem

The interviewer runs a fast spoken round on classical machine learning and statistics. You do not write code in this part. You answer each question aloud, and you write short derivations when asked.

1. **Linear regression:** State what the model assumes, and justify the squared loss from a probability model.
2. **Logistic regression:** Define the model, derive its loss from the likelihood of binary labels, and explain why the loss uses a logarithm of the probability.
3. **Random Forest:** Define the model, say how a tree picks its candidate features at each split, and explain what averaging the trees does to the error.
4. **Optimizers:** Write the Adam update, then compare Adam, AdamW and SGD with momentum. Say when you would choose each one.
5. **Loss surface puzzle:** Two neural networks each have two layers. One is narrow and the other is wide. Decide which one is more likely to be caught in a poor local minimum, and defend the answer.
6. **Statistics and experiments:** Explain the bias-variance trade-off. Design and analyze an A/B test, including its power analysis, and name results that could surprise you.
7. **General breadth:** Compare supervised with unsupervised learning, and bagging with boosting. Describe ways to detect anomalies, choose `k` and visualize the result.

## Examples

These are the reported spoken prompts, restated as data.

| # | Prompt | Answer expected |
|---|---|---|
| 1 | Which assumptions does linear regression make, and why is the error squared? | A list and a derivation |
| 2 | What is logistic regression, and where does the log come from? | A definition and a derivation |
| 3 | What is a Random Forest, and which features does each split consider? | A definition and a rule |
| 4 | How does Adam work, and what are its strengths and weaknesses against SGD? | The update and a comparison |
| 5 | Of a narrow and a wide two-layer network, which gets stuck in local minima more easily? | A choice with a reason |
| 6 | What is the bias-variance trade-off? | A definition and an intuition |
| 7 | How would you plan and analyze an A/B test, and what surprises might show up? | A plan and a list of risks |
| 8 | How do supervised and unsupervised learning differ, and how would you build and plot an anomaly detector? | A comparison and a small design |

## Constraints

- The slot lasts 60 minutes, and part of it may go to other topics.
- The breadth part is oral, moves fast and has no coding.
- A good answer gives a definition and a one-line intuition. Speed counts more than depth until the interviewer asks for more.
- **Practice targets:** Write the four Adam lines in under 30 seconds. Derive each of the two losses in under 2 minutes. Explain the feature sampling rule of a Random Forest in one breath.

## Variants

- **Senior Applied Scientist phone screen:** The interviewer asks about bias and variance first. The next question compares linear regression with a neural network. Say which has higher bias, which has higher variance, and whether each effect appears on the training data or the test data.
- **L6 Ads breadth round:** Describe where NLP began and how early embedding models worked. Then name a recent LLM-based embedding model that you have used, and give its strengths and weaknesses. If you mention `text-embedding-3-small` or `text-embedding-3-large`, the interviewer may ask you to compare the two. Entry a173 covers this variant in depth.
- **Listing wording:** The listing summary speaks of feature selection with Random Forest. The detail page asks how features are picked at each split. Prepare both readings.

## Follow-ups

1. Compare Adam with AdamW, Adam with SGD plus momentum, and AdamW with Lion. Use three sentences for each pair, and end with your choice and its reason.
2. How would you notice that the linearity assumption fails, and what would you do?
3. How would you handle class imbalance in logistic regression? Compare resampling, class weights and focal loss.
4. What goes wrong when you read Random Forest feature importance with correlated features?
5. Why does the random choice of features matter if the trees are already bagged?
6. The interviewer may switch to a handwritten dynamic programming problem in the same slot. No specific problem is reported.

## Assumptions

- **Feature selection:** I read the Random Forest question as the choice of candidate features at each split. The answer also covers selecting features by importance.
- **Narrow versus wide:** Both networks use the same data, loss, nonlinear activation, optimizer and sensible initialization. "Wide" means that the hidden layer is large relative to the number of training examples. "Stuck" refers to training loss and not to test error.
- **Two layers:** The network has one hidden layer and one output layer.
- **Choosing `k`:** The source does not say which `k` it means. I take it as the number of clusters first, and I also answer for nearest neighbors and for cross-validation folds.
- **A/B test:** The default case is a two-sided test with a 50/50 split by user, a 5% significance level and 80% power.
- **Adam constants:** I use the common defaults $\beta_1=0.9$, $\beta_2=0.999$ and $\epsilon=10^{-8}$, because the source gives no values.
- **Weight decay notation:** The decay term in AdamW is multiplied by the learning rate, as in the source and in common libraries.
- **Worked numbers:** All numerical examples in the answer are invented for practice and are not part of the report.
