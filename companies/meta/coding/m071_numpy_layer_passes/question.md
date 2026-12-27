# m071: Forward and backward pass of a layer in NumPy

- **Kind:** coding
- **Topic:** ML coding from scratch
- **Roles:** MLE
- **Level:** not stated
- **Round:** ML coding
- **Reported month:** Sep 2026
- **Mentions:** 1
- **Difficulty:** medium (my estimate, because the source gives no rating)
- **Source:** a reported Meta interview (Sep 2026). Only a title and three keywords were available. The keywords are NumPy, forward and backward, and MLE. An MLE loop report from the same month also names this task as an example of the ML coding round.

## Problem

Write one neural network layer in NumPy, with its forward pass and its backward pass. Do not use PyTorch, JAX or any other framework that computes gradients for you.

The source does not name the layer type. This entry uses a fully connected (dense) layer, which is the standard form of the task. The interface below is mine.

The layer has a weight matrix `W` of shape `(d, m)` and a bias vector `b` of shape `(m,)`. A batch `X` holds `n` rows of `d` features.

- `DenseLayer(weights, bias)` stores the parameters.
- `forward(X)` returns `Y = X W + b`, which has shape `(n, m)`.
- `backward(G)` receives `G`, the gradient of a scalar loss `L` with respect to `Y`. It returns three arrays: the gradients of `L` with respect to `X`, `W` and `b`, in that order.

Then show that your gradients are right. Write these two functions:

- `numerical_gradient(function, point, step)` estimates the gradient of any scalar function by finite differences.
- `dense_gradient_error(layer, X, G, step)` compares the three arrays from `backward` with finite differences and returns the largest relative error.

## Examples

The source shows no examples. I made all of these.

**Example 1:** a dense layer with `d = 2`, `m = 3` and `n = 2`.

```text
W = [[1, 2, 0], [0, -1, 3]]
b = [1, 0, -1]
X = [[1, 2], [3, -1]]
forward(X)  = [[2, 0, 5], [4, 7, -4]]

G = [[1, 0, -1], [2, 1, 0]]
backward(G) = gradient for X: [[1, -3], [4, -1]]
              gradient for W: [[7, 3, -1], [0, -1, -2]]
              gradient for b: [3, 1, -1]
```

**Example 2:** the function `f(p) = p[0]^2 + 3 p[1]` at the point `[2, 5]`. `numerical_gradient` returns about `[4, 3]`.

**Example 3:** the layer, `X` and `G` of example 1. `dense_gradient_error` returns a value below `1e-7`.

## Constraints

The source gives no limits. I chose these.

- `d` and `m` are at least 1. The batch size `n` may be 0.
- Results use 64-bit floats, and integer inputs are converted.
- Neither pass uses a Python loop over rows or features.
- Wrong shapes raise `ValueError`. A call to `backward` before any `forward` raises `RuntimeError`.

## Variants

The source lists none. I added these because they are natural next steps.

1. **Activation layer:** write `ReluLayer` with the same `forward` and `backward` interface. It has no parameters, so `backward` returns only the gradient for the input. For the input `[[-2, 0, 3]]` and `G = [[5, 5, 5]]`, the output is `[[0, 0, 3]]` and the gradient is `[[0, 0, 5]]`.
2. **Classification loss:** write `softmax_cross_entropy(logits, labels)`. It returns the mean loss over the batch and the gradient with respect to the logits. For the logits `[[0, 0]]` and the labels `[0]`, the loss is `ln 2` and the gradient is `[[-0.5, 0.5]]`.
3. **Sequence input:** let `DenseLayer` accept an input of shape `(batch, time, d)`, or any larger number of leading axes. The same weights apply at every position.

## Follow-ups

The source lists none. I added these.

1. How would you chain several layers and train them?
2. How do you choose the finite difference step, and what error do you accept?
3. What does the forward pass have to keep in memory, and how can you reduce it?
4. The same layer is used twice in one network. What changes?
5. How would you extend this to a convolution or to layer normalization?

## Assumptions

- **Layer type:** the source does not name it, so I use a dense layer.
- **Layout:** each example is a row, and the weights have shape `(d, m)`. PyTorch stores the transpose, `(m, d)`.
- **Averaging:** `backward` does not divide by the batch size. The loss does any averaging, and `G` already includes it.
- **Return values:** `backward` returns new arrays. It does not add to earlier gradients and it does not update the parameters.
- **Repeated calls:** `backward` uses the most recent `forward` call, and it may be called more than once.
- **Changed inputs:** the layer copies the parameters and the input. A later change to the caller's arrays has no effect.
- **Changed parameters:** `layer.weights` and `layer.bias` may be updated in place after `backward`. An update between `forward` and `backward` is not supported.
- **Shapes:** `X` needs at least two axes, and `G` must have exactly the shape of the last output. Nothing is broadcast.
- **Empty batch:** `forward` returns shape `(0, m)`, and the gradients for `W` and `b` are zeros. The mean loss of an empty batch is undefined, so `softmax_cross_entropy` raises `ValueError`.
- **Tie at zero:** the ReLU gradient at an input of exactly 0 is 0.
- **Labels:** labels are integers from 0 to the number of classes minus 1. Negative, too large, boolean and floating-point labels raise `ValueError`.
- **Relative error:** for a returned value `a` and an estimate `e`, the error is `|a - e| / max(1, |a|, |e|)`. For an empty array it is 0. If any returned value or estimate is NaN or infinite, `dense_gradient_error` returns infinity, so a broken gradient cannot pass.
- **Step:** the finite difference step must be positive and finite, or the function raises `ValueError`.
- **Special values:** NaN and infinity in the inputs are not checked, and they pass through the arithmetic. The gradient check is the one exception, as stated above.
