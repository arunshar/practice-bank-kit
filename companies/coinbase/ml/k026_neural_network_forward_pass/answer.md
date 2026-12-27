# k026 answer bank: fill in the output of a small neural network

**How to use this file:** Finish the four sheets in `question.md` first. Then check the numbers in Part A, and say each one-breath answer in Part B aloud.

**Answer shape:** Say the layout, compute $z$, apply the activation, and move to the next layer. Write every intermediate value, because a grader can then give credit for each step.

**Checked numbers:** I computed every value in this file with a short script. I also checked the gradients in concept 12 against finite differences.

## Part A: Solved sheets

### Sheet A: ReLU hidden layer

$$
\begin{aligned}
z_1 &= 0.5(1) - 0.5(-2) + 0.5 = 2 \\
z_2 &= 1(1) + 1(-2) + 0.5 = -0.5 \\
z_3 &= -1(1) - 1(-2) + 0 = 1
\end{aligned}
$$

ReLU keeps 2 and 1, and it sets the negative value to 0. The hidden output is $a = (2, 0, 1)$.

$$
z_{\text{out}} = 0.5(2) - 2(0) - 1.5(1) + 1 = 0.5, \qquad \hat y = \sigma(0.5) = 0.6225
$$

### Sheet B: sigmoid hidden layer

The hidden $z$ values do not change. The hidden output becomes $a = (0.8808, 0.3775, 0.7311)$.

$$
z_{\text{out}} = 0.5(0.8808) - 2(0.3775) - 1.5(0.7311) + 1 = -0.4113, \qquad \hat y = \sigma(-0.4113) = 0.3986
$$

The predicted class flips at a threshold of 0.5. Hidden unit 2 was off under ReLU, but it sends 0.3775 forward under sigmoid, and its outgoing weight is -2.

### Sheet C: missing parameters

- **Hidden 1:** $w(1) + 0.5(3) - 1 = 2.5$, so $w = 2$. The value is positive, so $a = 2.5$.
- **Hidden 2:** $z = 1 - 3 + b = b - 2$, and $a = 0$ means only that $z \le 0$. Any $b \le 2$ works, so $b$ cannot be found.
- **Output:** The inverse of sigmoid gives $z = \ln(0.7311 / 0.2689) = 1.000$. Then $2(2.5) + 4(0) + c = 1$, so $c = -4$.

The trap is hidden unit 2. Sigmoid has an inverse, but ReLU loses all information about a negative input.

### Sheet D: missing code

```python
import math

def relu(z):
    return max(0.0, z)

def sigmoid(z):
    if z >= 0:
        return 1.0 / (1.0 + math.exp(-z))
    return math.exp(z) / (1.0 + math.exp(z))

def forward(batch, layers):
    """layers is a list of (weights, biases, activation) in order."""
    outputs = []
    for row in batch:
        a = list(row)
        for weights, biases, activation in layers:
            z = [sum(w * v for w, v in zip(unit, a)) + b
                 for unit, b in zip(weights, biases)]
            a = [activation(value) for value in z]
        outputs.append(a)
    return outputs

layers = [
    ([[0.5, -0.5], [1, 1], [-1, -1]], [0.5, 0.5, 0], relu),
    ([[0.5, -2, -1.5]], [1], sigmoid),
]
result = forward([[1, -2], [0, 0]], layers)
print([[round(v, 4) for v in row] for row in result])  # [[0.6225], [0.5622]]
```

For the row $(0, 0)$, each hidden $z$ equals its bias. The hidden output is $(0.5, 0.5, 0)$, the output $z$ is 0.25, and $\sigma(0.25) = 0.5622$. A zero input is a quick test that the code uses the biases.

**Cost:** One row costs one multiplication and one addition for each weight. That is $O(\sum_l n_{l-1} n_l)$ time per row, where $n_l$ is the number of units in layer $l$.

## Part B: Concepts

### 1. Forward pass

**One breath:** The forward pass computes the output from the input, one layer at a time. Each layer takes a weighted sum, adds a bias and applies an activation. The result becomes the input of the next layer.

**Math:** Start with $a^{(0)} = x$.

$$
z^{(l)} = W^{(l)} a^{(l-1)} + b^{(l)}, \qquad a^{(l)} = g_l\big(z^{(l)}\big), \qquad \hat y = a^{(L)}
$$

**Intuition:** Each hidden unit asks one simple question about its input. The next layer combines those answers into a harder question.

**Follow-up:** Why does training store the intermediate values?

**Answer:** Backpropagation needs them. The gradient of a weight is the error at its unit times the activation that entered it. Inference can discard each layer once the next one is done.

### 2. One neuron and its bias

**One breath:** A neuron computes a dot product between its weights and its inputs, adds a bias, and applies an activation. The bias moves the point where the unit turns on.

**Math:**

$$
a = g\Big(\sum_j w_j x_j + b\Big)
$$

**Intuition:** The equation $w^\top x + b = 0$ is a line or a plane in the input space. The weights set its direction, and the bias shifts it away from the origin.

**Follow-up:** What breaks without a bias?

**Answer:** Every boundary must pass through the origin. A ReLU network without biases also returns a score of 0 for a zero input, whatever its weights are. In Sheet A, removing all biases gives an output $z$ of -0.75 and a prediction of 0.3208, so the predicted class changes.

### 3. Sigmoid

**One breath:** Sigmoid maps any real number into the interval from 0 to 1. I use it at the output for a yes or no label, because I can read the result as a probability. I avoid it in deep hidden stacks, because its slope is at most 0.25.

**Math:**

$$
\sigma(z) = \frac{1}{1 + e^{-z}}, \qquad \sigma(-z) = 1 - \sigma(z), \qquad \sigma'(z) = \sigma(z)\big(1 - \sigma(z)\big) \le \tfrac14
$$

$$
\sigma^{-1}(p) = \ln\frac{p}{1-p}
$$

| $z$ | 0 | 0.5 | 1 | 2 | 3 |
|---|---|---|---|---|---|
| $\sigma(z)$ | 0.5000 | 0.6225 | 0.7311 | 0.8808 | 0.9526 |

**Intuition:** The input is the log of the odds, and sigmoid turns it back into a probability. The symmetry rule gives the negative inputs for free, so $\sigma(-1) = 0.2689$.

**Follow-up:** How do you estimate a sigmoid value without a calculator?

**Answer:** Near zero I use $\sigma(z) \approx 0.5 + z/4$. It gives 0.625 at $z = 0.5$, and the true value is 0.6225. For larger inputs I interpolate between the values in the table.

### 4. ReLU

**One breath:** ReLU returns the input when it is positive and zero otherwise. It is cheap, and its slope is 1 on the positive side, so gradients pass through active units without shrinking. Its risk is a unit that outputs zero for every row and stops learning.

**Math:**

$$
\mathrm{ReLU}(z) = \max(0, z), \qquad \mathrm{ReLU}'(z) = \begin{cases} 1 & z > 0 \\ 0 & z < 0 \end{cases}
$$

The derivative does not exist at $z = 0$. Common libraries use 0 there.

**Intuition:** ReLU works as a gate. For one input, the open gates select a purely linear network, so the whole function is made of flat pieces that join.

**Follow-up:** How do you fix dead units?

**Answer:** I lower the learning rate first, because one large step can push the bias far below zero. I also check the initialization. Leaky ReLU or GELU keeps some gradient on the negative side.

### 5. Why a nonlinear activation is needed

**One breath:** Without an activation, a stack of layers collapses into one linear layer. The extra depth then adds parameters but no new kind of function.

**Math:**

$$
W_2 (W_1 x + b_1) + b_2 = (W_2 W_1)\, x + (W_2 b_1 + b_2)
$$

**Intuition:** A linear map of a linear map is still linear. In Sheet A, removing the hidden ReLU changes the output $z$ from 0.5 to 1.5, and the model becomes plain logistic regression.

**Follow-up:** Which simple function shows the limit?

**Answer:** XOR shows it, because no single line separates its two classes. One hidden layer with two ReLU units solves it with $\mathrm{ReLU}(x_1 + x_2) - 2\,\mathrm{ReLU}(x_1 + x_2 - 1)$.

### 6. Shapes and parameter count

**One breath:** I write the shapes before I multiply. A layer from $m$ inputs to $n$ units has an $n \times m$ weight matrix and $n$ biases, so it has $n(m+1)$ parameters.

**Math:** For Sheet A, the sizes are 2, 3 and 1.

$$
W^{(1)} \in \mathbb{R}^{3 \times 2}, \quad b^{(1)} \in \mathbb{R}^{3}, \quad W^{(2)} \in \mathbb{R}^{1 \times 3}, \quad b^{(2)} \in \mathbb{R}, \qquad 3(2+1) + 1(3+1) = 13
$$

**Intuition:** Each row of the matrix belongs to one receiving unit. The inner sizes must match, and the outer sizes give the result.

**Follow-up:** The sheet gives a $2 \times 3$ matrix for this hidden layer. What do you do?

**Answer:** The sheet stores the weights by sending unit, so I use $z = W^\top x + b$. A square matrix hides this problem because both products are valid, so I ask about the layout before I start.

### 7. Finding a missing value

**One breath:** I write the equation of the unit that holds the blank and solve for it. I can step backward through sigmoid with the logit. I cannot step backward through ReLU when its output is zero.

**Math:** One missing weight $w_k$ needs $z$ and all the other terms.

$$
w_k = \frac{z - b - \sum_{j \ne k} w_j x_j}{x_k}, \qquad x_k \ne 0
$$

**Intuition:** One equation fixes one unknown. The blank must also affect $z$, so a weight on a zero input can take any value.

**Follow-up:** How many examples do you need to recover all weights of one sigmoid unit with $d$ inputs?

**Answer:** The unit has $d + 1$ unknowns. I need $d + 1$ exact outputs, and the input rows with an added column of ones must be linearly independent. I then take the logit of each output and solve a linear system.

### 8. Batched forward pass

**One breath:** I stack the examples as rows of a matrix and replace the loops with matrix products. With rows as examples, the weight matrix is transposed, and the bias is added to every row by broadcasting.

**Math:**

$$
Z = X W^\top + \mathbf{1} b^\top, \qquad X \in \mathbb{R}^{B \times m}, \; W \in \mathbb{R}^{n \times m}, \; Z \in \mathbb{R}^{B \times n}
$$

```python
import numpy as np

X = np.array([[1, -2], [0, 0]], dtype=float)
W1 = np.array([[0.5, -0.5], [1, 1], [-1, -1]])
b1 = np.array([0.5, 0.5, 0.0])
W2 = np.array([[0.5, -2.0, -1.5]])
b2 = np.array([1.0])

H = np.maximum(0.0, X @ W1.T + b1)
Y = 1.0 / (1.0 + np.exp(-(H @ W2.T + b2)))
print(Y.round(4).tolist())  # [[0.6225], [0.5622]]
```

**Intuition:** The arithmetic is the same for every row, so the hardware can do the rows together.

**Follow-up:** Which bug does broadcasting hide?

**Answer:** A bias of shape $(B, 1)$ also adds without an error, but it gives one value per row when we need one per unit. I assert the shapes of $Z$ and $b$ to catch it.

### 9. Numerical safety

**One breath:** The plain sigmoid formula computes $e^{-z}$, which overflows for a very negative $z$. I use the equal form $e^{z}/(1+e^{z})$ on the negative side. For training, I compute the loss from the logit and skip the explicit sigmoid.

**Math:** The binary cross-entropy from a logit $z$ and a label $y$ has this safe form.

$$
L = \max(z, 0) - z y + \ln\big(1 + e^{-|z|}\big)
$$

**Intuition:** Every exponent in the safe forms is zero or negative, so no term can overflow.

**Follow-up:** What goes wrong if you take the log of a rounded probability?

**Answer:** A large logit rounds the probability to exactly 1. The term $\ln(1 - \hat y)$ is then minus infinity. The logit form stays finite.

### 10. Choosing the output layer

**One breath:** The task picks the output activation. A yes or no label uses one sigmoid. One class out of many uses softmax. Several independent labels use one sigmoid each, and regression uses no activation.

**Math:**

$$
\mathrm{softmax}(z)_k = \frac{e^{z_k}}{\sum_j e^{z_j}}
$$

The logits $(2, 1, 0)$ give $(0.6652, 0.2447, 0.0900)$.

**Intuition:** Softmax makes the classes compete for a total of 1. Separate sigmoids let several labels be true together.

**Follow-up:** How is sigmoid related to softmax?

**Answer:** Sigmoid is softmax with two classes and logits $(z, 0)$. Only the difference between the two logits matters, so one logit is enough.

### 11. Sigmoid or ReLU in hidden layers

**One breath:** I start with ReLU or a smooth relative such as GELU for hidden layers. Sigmoid saturates at both ends, so its gradient fades with depth. I keep sigmoid for outputs and for gates, such as those in an LSTM.

**Math:** The activation slopes multiply along a path through $L$ sigmoid layers, so their product has this bound.

$$
\prod_{l=1}^{L} \sigma'\big(z^{(l)}\big) \le \left(\tfrac14\right)^L, \qquad \left(\tfrac14\right)^{10} \approx 9.5 \times 10^{-7}
$$

**Intuition:** Each sigmoid layer passes back at most a quarter of the signal before the weights act. An active ReLU passes all of it.

**Follow-up:** Do large weights solve the problem for sigmoid?

**Answer:** They usually do not. Large weights push $z$ into the flat ends, where the slope is far below 0.25. Good initialization, normalization and skip connections are more reliable.

### 12. Loss, gradients and one training step

**One breath:** For a sigmoid output with binary cross-entropy, the error at the output logit is the prediction minus the label. I send that error back through the weights and multiply by the activation slope at each hidden unit.

**Math:** Take Sheet A with the label $y = 1$. The loss is $L = -\ln(0.6225) = 0.4741$.

$$
\delta_{\text{out}} = \hat y - y = -0.3775, \qquad \frac{\partial L}{\partial W^{(2)}} = \delta_{\text{out}}\, a^\top = (-0.7551,\; 0,\; -0.3775)
$$

$$
\delta_{\text{hid}} = \delta_{\text{out}}\, W^{(2)\top} \odot \mathrm{ReLU}'(z) = (-0.1888,\; 0,\; 0.5663)
$$

$$
\frac{\partial L}{\partial W^{(1)}} = \delta_{\text{hid}}\, x^\top = \begin{pmatrix} -0.1888 & 0.3775 \\ 0 & 0 \\ 0.5663 & -1.1326 \end{pmatrix}
$$

The bias gradients equal the $\delta$ values. One gradient descent step with a learning rate of 0.1 moves the prediction from 0.6225 to 0.7839, and the loss falls to 0.2435.

**Intuition:** Hidden unit 2 was closed for this input. It did not affect the output, so none of its weights receive a gradient.

**Follow-up:** Why does the output error have no $\sigma'(z)$ term?

**Answer:** The cross-entropy derivative is $(\hat y - y)/(\hat y(1-\hat y))$. Its denominator cancels the sigmoid slope exactly. Squared error keeps the slope, so a confident wrong answer learns slowly.

### 13. Weight initialization

**One breath:** Equal starting weights make all hidden units in a layer compute the same value and receive the same gradient. They stay copies of each other. Random weights break this symmetry, and their scale should match the layer size.

**Math:** He initialization suits ReLU, and Xavier initialization suits tanh or sigmoid.

$$
\mathrm{Var}(w) = \frac{2}{n_{\text{in}}} \;\text{(He)}, \qquad \mathrm{Var}(w) = \frac{2}{n_{\text{in}} + n_{\text{out}}} \;\text{(Xavier)}
$$

**Intuition:** ReLU removes about half of a symmetric signal, so He initialization doubles the variance to keep the scale steady.

**Follow-up:** Can the biases start at zero?

**Answer:** Yes, because random weights already make the units different. For rare positive labels, I may set the output bias to the logit of the base rate, so the first predictions are sensible.

## Part C: Rapid fire

1. **What is $\sigma(0)$?** It is 0.5.
2. **What is $\sigma(-2)$?** It is $1 - 0.8808 = 0.1192$.
3. **What is the largest slope of sigmoid?** It is 0.25, at $z = 0$.
4. **What is ReLU of -3?** It is 0.
5. **Which $z$ gives a sigmoid output above 0.5?** Any positive $z$ does, so the class needs only the sign.
6. **Can a sigmoid output equal exactly 1?** It cannot in exact math, but floating point rounds it to 1 for a large $z$.
7. **Is ReLU linear?** No. It is linear on each side of zero, and the bend at zero makes it nonlinear.
8. **Does ReLU have an inverse?** It does not, because every negative input maps to 0.
9. **How many parameters does a 4-5-3 network with biases have?** It has $5(4+1) + 3(5+1) = 43$.
10. **How many multiplications does one row need in a 2-3-1 network?** It needs $2 \cdot 3 + 3 \cdot 1 = 9$ for the weighted sums.
11. **What does a zero input produce in the first layer?** Each $z$ equals the bias of its unit.
12. **Does the order of the hidden units matter?** It does not, as long as the outgoing weights move with their units.
13. **What is the range of tanh?** It is from -1 to 1, and it is centered at zero.
14. **Why is a ReLU a poor output unit for a probability?** It has no upper limit, and it gives no gradient when its input is negative.
15. **Which output activation suits a price prediction?** The identity suits it, or an exponential of a predicted log price when the price must be positive.
16. **What does a dead ReLU look like in the data?** Its output is 0 for every training row.
17. **Do dropout and batch norm change the forward pass at inference?** Yes. Dropout is turned off, and batch norm uses its stored averages.
18. **Does the universal approximation theorem promise good training?** It does not. It says that suitable weights exist, and it does not say that training finds them.
19. **What is the most common hand error?** People drop a bias or a minus sign, so write each product before you add.
20. **When do you round?** Round only at the end, because early rounding can change the last digit.

## Part D: Checklist for the real sheet

1. Ask whether rows of the matrix are receiving units, and ask about the rounding rule.
2. Write the shape of every matrix and vector.
3. Compute all $z$ values of one layer, and then apply the activation to all of them.
4. Check that each ReLU output is at least 0 and that each sigmoid output is between 0 and 1.
5. Compare the sign of the last $z$ with the final answer. A positive $z$ must give more than 0.5.
