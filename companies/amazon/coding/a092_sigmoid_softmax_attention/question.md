# a092: Sigmoid, softmax and attention from scratch

**Metadata:** kind coding | topic ML coding from scratch | roles RS | level untagged | round ML breadth and depth phone screen | reported month untagged | mentions 1 | difficulty medium | listed frequency single report

**Source:** a reported Amazon interview (month untagged). Only a two-sentence summary was available. It names the three functions and describes the round. The signatures, shapes, examples, limits, variants and follow-ups below were added for this bank.

## Problem

An interviewer talks through your machine learning projects. When the talk reaches an idea, you are asked to write it by hand. Three functions come up during the call, so this does not feel like a standard algorithm round.

Write them without a machine learning library:

1. `sigmoid(x)` takes one number and returns the logistic sigmoid of it.
2. `softmax(values)` takes a list of numbers and returns a list of probabilities with the same length.
3. `attention(queries, keys, values, mask=None)` returns the pair `(outputs, weights)` of scaled dot-product attention.

The inputs of `attention` are matrices, stored as lists of rows:

- `queries` has $m$ rows of width $d$.
- `keys` has $n$ rows of width $d$.
- `values` has $n$ rows of width $v$. Row $j$ of `values` belongs to row $j$ of `keys`.
- `mask` is `None` or an $m \times n$ matrix of booleans. `True` means that the query may see the key.
- `outputs` is $m \times v$, and `weights` is $m \times n$.

## Examples

The source shows no examples. All five were added for this bank, and the decimals are rounded.

**Example 1:**

```
sigmoid(0)  = 0.5
sigmoid(2)  = 0.880797
sigmoid(-2) = 0.119203
```

**Example 2:** `softmax([1, 2, 3]) = [0.090031, 0.244728, 0.665241]`

**Example 3:** `softmax([1000, 1000]) = [0.5, 0.5]`

**Example 4:**

```
queries = [[1, 0]]
keys    = [[1, 0], [0, 1]]
values  = [[10, 0], [0, 10]]
weights = [[0.669762, 0.330238]]
outputs = [[6.697615, 3.302385]]
```

**Example 5:** The keys and values are those of Example 4, and the queries equal the keys.

```
mask    = [[True, False], [True, True]]
weights = [[1, 0], [0.330238, 0.669762]]
outputs = [[10, 0], [3.302385, 6.697615]]
```

## Constraints

The source gives no limits. These were chosen for this bank:

- Use only the Python standard library.
- `sigmoid` and `softmax` must give a correct answer for any finite float, including values near $\pm 10^{308}$.
- $m$, $n$, $d$ and $v$ are each between 1 and about 200.
- Bad input raises `ValueError`. The Assumptions list gives the exact rules.

## Variants

The source shows no variants. These were added for this bank, and `solution.py` implements all of them.

1. **Temperature:** Write `softmax_with_temperature(values, temperature)`, which returns the softmax of `values[i] / temperature`.
2. **Log probabilities:** Write `log_softmax(values)`. It must stay correct when a probability is too small for a float. For example, `log_softmax([0, -2000])` is `[0, -2000]`.
3. **Sigmoid gradient:** Write `sigmoid_derivative(x)`, and keep it accurate at `x = 50`.
4. **Softmax gradient:** Write `softmax_jacobian(values)`, where entry `[i][j]` is the derivative of output `i` by input `j`.
5. **Causal attention:** Write `causal_mask(length)`, which lets position `i` see position `j` only if `j <= i`.

## Follow-ups

The source shows no follow-ups. These are likely ones, added for this bank.

1. Why does attention divide by $\sqrt{d}$?
2. How are sigmoid and softmax related, and when do you use each one?
3. What gradient reaches the logits under cross-entropy loss?
4. How do you compute binary cross-entropy from a logit safely?
5. How would you vectorize attention, and what does it cost for long sequences?
6. How do you extend this to multiple heads and to a cache for decoding?
7. How do padding masks and causal masks combine?

## Assumptions

- **Definitions:** Sigmoid is $1/(1+e^{-x})$. Softmax is $e^{x_i}/\sum_j e^{x_j}$. The attention weights are the softmax of $QK^T/\sqrt{d}$ over the keys, and the outputs are the weights times $V$.
- **Projections:** The inputs are already projected. There is one head, no batch dimension, no dropout and no learned parameter.
- **Numbers:** An input number is a float or an int that fits in a float. A larger int is outside the contract. Results are floats, and tests compare them with a small tolerance.
- **Special values in sigmoid:** Positive infinity gives 1.0, negative infinity gives 0.0, and NaN raises `ValueError`.
- **Special values in softmax:** Negative infinity marks a hidden entry and gets exactly 0.0. An empty list, NaN, positive infinity, or a list with no finite value raises `ValueError`.
- **Ties:** Equal inputs to softmax get equal outputs.
- **Temperature:** It must be finite and greater than zero. Zero raises `ValueError`.
- **Mask:** Every entry must be a `bool`. Masks made of 0 and 1 or of 0 and negative infinity raise `ValueError`, because the two conventions are easy to confuse.
- **Fully hidden query:** Its weights and its output are rows of zeros. This differs from `softmax`, which raises when nothing is visible.
- **Empty or mismatched matrices:** A matrix with no rows or no columns, a ragged matrix, an entry that is not finite, or a shape mismatch raises `ValueError`.
- **Score overflow:** If a product or a running sum in the dot product of a visible pair is too large for a float, `attention` raises `ValueError`. This holds even when later terms would cancel it. The score of a hidden pair does not matter.
- **Causal mask:** A position sees itself. A length below 1 raises `ValueError`.
