# i049: Rapid-fire quiz: gradients, activations, normalization and learning rate

**Kind:** ml-fundamentals | **Topic:** deep learning basics | **Roles:** MLE | **Level:** untagged | **Round:** first half of the MLE phone screen, sometimes a warm-up in a technical screen or an onsite | **Reported month:** Nov 2026 (last asked 3 Nov 2026) | **Mentions:** 2 (shared with i048) | **Difficulty:** medium

**Source:** a reported Pinterest interview (Nov 2026). The question page rates the quiz as high frequency. The trend guide counts two mentions and links reports from June and July 2026.

## Problem

The interviewer asks a fast series of short questions aloud, and you answer aloud without writing code. This entry covers the half of the quiz about how deep networks train. Its sibling i048 (generalization_and_regularization) covers the other half.

Answer each question in 30 to 60 seconds, and include one concrete example.

1. **Vanishing and exploding gradients:** What makes a gradient shrink or blow up? In a fully connected network, which end suffers more, the input end or the output end?
2. **Activation functions:** Which activations are less likely to cause vanishing gradients?
3. **Architecture:** Which design choices keep gradients healthy in a deep network? How exactly does a residual or skip connection help?
4. **Normalization:** What job do batch normalization and related methods do?
5. **Learning rate:** What do you see when the learning rate is too high, and when it is too low? At what value does the loss begin to swing up and down?
6. **Cross-entropy:** Derive the cross-entropy loss for a binary classifier.

## Examples

The reports give no numeric example. The data below was written for this bank, so that you can practice the arithmetic by hand.

**Example 1, three-layer toy network:** Each layer has one sigmoid unit. The input is $x=1$, every weight is 1, every bias is 0, the label is 0, and the loss is binary cross-entropy.

Expected output, from the output layer back to the input layer: the weight gradients are 0.447, 0.106 and 0.029.

**Example 2, the learning rate limit:** The loss is $L(\theta)=\tfrac12\lambda\theta^2$ with $\lambda=10$ and a starting point $\theta=1$.

| Learning rate | Expected loss over the first four values |
|---|---|
| 0.02 | 5.00, 3.20, 2.05, 1.31 |
| 0.10 | 5.00, 0, 0, 0 |
| 0.20 | 5.00, 5.00, 5.00, 5.00 |
| 0.25 | 5.00, 11.25, 25.31, 56.95 |

**Example 3, binary cross-entropy:** The label is 1.

Expected output: a predicted probability of 0.9 costs 0.105, 0.5 costs 0.693, and 0.01 costs 4.605.

**Example 4, batch normalization:** One feature has the values 2, 4, 6 and 8 in a batch.

Expected output: the mean is 5, the variance is 5, and the normalized values are about -1.342, -0.447, 0.447 and 1.342.

## Constraints

- The quiz is spoken, and it needs no code.
- It has 5 to 10 short questions in 20 to 30 minutes.
- Each answer should last 30 to 60 seconds. One answer of three minutes leaves too little time for the rest.
- A wrong answer can end the round before the coding part begins.
- An answer needs a concrete example as well as a definition.

## Variants

1. **Mixed quiz:** The interviewer mixes these questions with the ones in i048. Those cover overfitting, regularization, bias and variance, L1 and L2, dropout, a gap between training and test accuracy, and parameters that go to zero.
2. **Warm-up version:** A technical screen or an onsite round opens with a few of these questions and then moves to its main topic.
3. **MLE intern version:** One intern interview spent about ten minutes on past experience, asked three short fundamentals questions, and then gave a Hard coding problem close to i010.

## Follow-ups

These follow-ups come from the reports:

1. In a fully connected network, does the vanishing happen near the input or near the output, and why?
2. Can you show the direction on a three-layer toy network?
3. How does a skip connection improve the gradient flow?
4. At what learning rate does the loss start to swing?
5. Where have you seen this in your own work? The interviewer usually moves from the textbook answer to your experience. The source ties this mainly to the question about high training accuracy with low test accuracy, which i048 covers.

These follow-ups are likely, and this bank added them:

6. Do exploding gradients also hit the input end hardest?
7. What is a dead ReLU, and how do you fix it?
8. What does batch normalization do at inference, and when would you choose layer normalization?
9. Why does cross-entropy train a classifier better than squared error?
10. How do you find and fix a gradient problem in a real training run?

## Assumptions

1. **Expected direction:** The source expects one specific end as the answer to the direction question. `answer.md` leads with it and keeps the exceptions for a follow-up.
2. **Which gradient:** The question can mean the error signal at a layer or the gradient of its weights. This entry reports weight gradients unless it says otherwise.
3. **Network in the direction question:** The network is deep and fully connected, it uses sigmoid or tanh, and it has no residual connections or normalization.
4. **Swinging loss:** The reports do not say which value they expect. This entry derives a limit for the quadratic in Example 2 and shows how to measure one for a real model.
5. **Optimizer:** The learning rate question means plain gradient descent first. Momentum, mini-batch noise and Adam come as follow-ups.
6. **Normalization scope:** Batch normalization is the main topic. Layer normalization and RMSNorm are the comparison.
7. **Label encoding:** The derivation uses $y\in\{0,1\}$ and a sigmoid output.
8. **Mention count:** The two mentions belong to the whole quiz, so i048 and i049 share them.
