# k026: Fill in the output of a small neural network

**Kind:** ml-fundamentals | **Topic:** deep learning basics | **Roles:** MLE | **Level:** untagged | **Round:** ML coding or ML assessment, exact round untagged | **Reported month:** May 2026 | **Mentions:** 2 | **Difficulty:** untagged

**Source:** a reported Coinbase interview (May 2026). Only one row of a trend guide was available. It gives the title, a count of 2, and three facts: the task is a forward computation with blanks, the activations are sigmoid or ReLU, and the goal is the output. The same guide tells MLE candidates to practice this computation by hand.

**What is rebuilt:** The networks, the weights, the blanks, the code skeleton and the rounding rule below were written for this bank. The source shows none of them.

## Problem

You get a small fully connected network with its inputs, weights, biases and activation functions. Compute the values layer by layer, fill in each blank, and report the network output.

Every layer follows the same two steps. It first forms a weighted sum of its inputs plus a bias, which is called $z$. It then applies the activation to get $a$. Row $i$ of a weight matrix holds the weights that enter unit $i$.

**Sheet A, ReLU hidden layer:** The input is $x = (1, -2)$. The hidden layer has three ReLU units, and the output layer has one sigmoid unit.

| unit | weights | bias | $z$ | $a$ |
|---|---|---|---|---|
| hidden 1 | 0.5, -0.5 | 0.5 | ____ | ____ |
| hidden 2 | 1, 1 | 0.5 | ____ | ____ |
| hidden 3 | -1, -1 | 0 | ____ | ____ |
| output | 0.5, -2, -1.5 | 1 | ____ | ____ |

**Sheet B, sigmoid hidden layer:** Keep every number from Sheet A, and change the three hidden activations to sigmoid. Fill in the same table again.

**Sheet C, missing parameters:** The input is $x = (1, 3)$. The hidden layer has two ReLU units, and the output unit is sigmoid. Some parameters are hidden, but some values are known. Find each hidden parameter, or say why it cannot be found.

| unit | weights | bias | $z$ | $a$ |
|---|---|---|---|---|
| hidden 1 | $w$ = ____, 0.5 | -1 | 2.5 | ____ |
| hidden 2 | 1, -1 | $b$ = ____ | not shown | 0 |
| output | 2, 4 | $c$ = ____ | ____ | 0.7311 |

**Sheet D, missing code:** Complete the four blanks so that the function returns the outputs for a batch of rows. Use only the standard library. Then run it on Sheet A with the rows `[1, -2]` and `[0, 0]`.

```python
import math

def relu(z):
    return ____                      # blank 1

def sigmoid(z):
    if z >= 0:
        return 1.0 / (1.0 + math.exp(-z))
    return ____                      # blank 2, safe for a very negative z

def forward(batch, layers):
    """layers is a list of (weights, biases, activation) in order."""
    outputs = []
    for row in batch:
        a = list(row)
        for weights, biases, activation in layers:
            z = ____                 # blank 3, one value per unit
            a = ____                 # blank 4
        outputs.append(a)
    return outputs
```

## Examples

The source shows no examples. This solved network was written for this bank, and it shows the expected format.

| item | value |
|---|---|
| input | $x = (2, 1)$ |
| hidden weights | row 1 is (1, -1), row 2 is (-1, 0.5) |
| hidden biases | (0, 0.5) |
| hidden activation | ReLU |
| output weights and bias | (2, -3) and -1 |
| output activation | sigmoid |
| hidden $z$ | (1, -1) |
| hidden $a$ | (1, 0) |
| output $z$ | 1 |
| output | 0.7311 |

## Constraints

- The source gives no numeric limits.
- Round only the final answers, and round them to four decimals.
- You may use a basic calculator for sigmoid values. You should still know $\sigma(0)$, $\sigma(\pm 1)$ and $\sigma(\pm 2)$ by heart.
- The target time is five minutes for each sheet.

## Variants

The source reports no separate variants. It names both activations, so Sheet A covers ReLU and Sheet B covers sigmoid. Sheets C and D are two other readings of a fill-in task.

## Follow-ups

The source reports no follow-ups. An interviewer would likely ask these questions next, and `answer.md` answers them.

1. What are the shapes of each weight matrix and bias vector, and how many parameters does the network have?
2. What happens if you remove the hidden activation?
3. When do you choose sigmoid, and when do you choose ReLU?
4. How does the output layer change for several classes or for regression?
5. How do you run a whole batch at once in NumPy?
6. How do you keep sigmoid from overflowing?
7. The true label for Sheet A is 1. What are the loss and the gradients, and what does one training step do?
8. What happens if all weights start at the same value?

## Assumptions

- **Weights, inputs and sizes:** The source hides them. We use two inputs and one hidden layer of two or three units, because that fits a hand computation.
- **Meaning of fill in:** The source does not say whether the blanks hold numbers or code. We practice both.
- **Weight layout:** Row $i$ holds the weights into unit $i$, so $z = Wx + b$. Ask about this first, because some sheets draw arrows and others use the transpose.
- **Bias:** Every unit has one, unless the sheet says that it is zero.
- **Output activation:** The output unit is sigmoid, which gives a probability for a yes or no label. The source does not state the output activation.
- **Rounding:** We carry full precision and round at the end to four decimals. The source states no rule.
- **Calculator and code:** The source does not say whether either is allowed. We allow a calculator for the sheets and the standard library for Sheet D.
- **Round:** The guide credits this question to the same two reports as the bagging, k-means and multiple-choice questions. We therefore expect one block among several in an MLE assessment, and that is an inference.
