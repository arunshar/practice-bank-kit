# i048: Rapid-fire quiz: overfitting, bias, variance and regularization

**Kind:** ml-fundamentals | **Topic:** classical ML and the bias-variance trade-off | **Roles:** MLE | **Level:** untagged | **Round:** first half of the MLE phone screen, and sometimes a warm-up in a technical screen or onsite, 30 minutes on the question page | **Reported:** Nov 2026 | **Mentions:** 2, shared with i049 | **Difficulty:** medium

**Source:** a reported Pinterest interview (Nov 2026). The full question page was available. It has no worked examples.

## Problem

The interviewer asks a run of short questions and you answer aloud without notes. This entry covers how a model generalizes. Entry i049 covers the other half of the same quiz, which is about gradients, activations, normalization, learning rate and cross-entropy.

1. Define overfitting. Explain how you would detect it and how you would prevent it.
2. Explain why models are regularized.
3. Define bias and variance. Describe the trade-off between them and name what moves each one.
4. Compare L1 and L2 regularization, and say when you would choose each.
5. Explain how dropout works and when it is switched off.
6. A model has high accuracy on the training data and low accuracy on the test data. Diagnose the cause.
7. The parameters of a model are going to zero. Say what that tells you.

## Examples

The source gives no numbers. The cases below were made for this bank, so you can practice with concrete values.

| Case | Data | Question to answer |
|---|---|---|
| A | Training accuracy 0.99, validation accuracy 0.71, test accuracy 0.70 | Which failure is this, and what do you check first? |
| B | Training accuracy 0.62, validation accuracy 0.61, a simple baseline at 0.60 | Is more regularization a good idea? |
| C | Training accuracy 0.95, random-split validation accuracy 0.94, next-week test accuracy 0.74 | Is this ordinary overfitting? |
| D | Unpenalized weights (3, 0.5), orthonormal features, penalty strength 1 | What weights do L1 and L2 return? |
| E | One activation of 10, dropout probability 0.2, inverted dropout | What values can the unit take in training and at inference? |
| F | Every weight of a click model is near 0, the click rate is 10%, and the log loss is stuck near 0.325 | What has the model learned? |

## Constraints

- The quiz has about 5 to 10 questions in 20 to 30 minutes.
- Each answer should take 30 to 60 seconds. A three-minute answer on overfitting leaves no time for the rest.
- Each answer should include one concrete example as well as the definition.
- Weak answers can end the round before the coding part starts.
- Reports about the process say that AI tools are allowed only in the AI-assisted coding round, so answer this quiz unaided.

## Variants

- **Phone screen form:** The quiz fills the first half of an MLE phone screen, and coding follows.
- **Warm-up form:** A few of the same questions open a technical screen or an onsite round.
- **Intern form:** One MLE intern interview used three short questions before coding.
- **Geometry form of the L1 and L2 question:** The interviewer does not accept "L1 is sparse and L2 is not" as a full answer. You must explain the difference with a picture of the two constraint regions. You must also say which use suits each penalty and why.

## Follow-ups

1. After the textbook diagnosis of case A, the interviewer asks for your own experience: when did you see a large gap between training and test results, and what did you do? Prepare three project stories.
2. On a system design prompt, the interviewer asks where the training data comes from. "User history" alone is judged too thin, so explain how you select positive and negative examples.

## Assumptions

- **Meaning of the mention count:** The question page marks the frequency as high, while the trend report counts 2 mentions. This entry records 2 because it is the only number given.
- **Reported month:** The page shows a last-asked date in November 2026, and the trend report links two reports from June and July 2026. This entry uses November 2026.
- **Loss for bias and variance:** The exact decomposition assumes squared error and independent, zero-mean noise. Other losses give the same intuition but need a different formula.
- **Convention for the penalties:** The answers use $\lambda\lVert w\rVert_1$ and $\frac{\lambda}{2}\lVert w\rVert_2^2$. The bias term is not penalized. Case D uses the loss $\frac12\lVert w-z\rVert_2^2$, where $z$ holds the unpenalized weights.
- **Dropout probability:** $p$ is the probability of dropping a unit. Some papers use $p$ for the probability of keeping it, so state your convention aloud.
- **"Parameters going to zero":** The question does not say how many parameters or how close to zero. The answer separates a few exact zeros, a broad collapse of all weights, and zero gradients, because each has a different cause.
- **Training data follow-up:** The product is not named. The answer assumes a model that ranks Pins on a home feed and predicts engagement such as saves.
