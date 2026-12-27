# p103: Train a text classifier on a labeled stream

**Kind:** coding | **Topic:** ML coding from scratch | **Roles:** MLE | **Level:** not stated | **Round:** phone screen, round 2 | **Reported:** Dec 2025 | **Mentions:** 1

**Source:** a reported Apple interview (Dec 2025).

## Problem

Text records arrive one at a time, and each record has a class label. Build a pipeline in a shared editor that does all of the following.

1. It processes each record as it arrives. It may not read the whole corpus first.
2. It produces a vector (an embedding) for each token and for each document.
3. It trains a classifier on the stream and predicts labels for new records.

The source states that word2vec pretraining and a Transformer are not wanted. It names this model:

- A document vector is the average of the vectors of its tokens.
- A linear layer with weights $W$ and bias $b$ turns the document vector into one score per class, and softmax turns the scores into probabilities.
- Each record causes one plain stochastic gradient step on $W$, $b$ and the token vectors.
- Tokens are not known ahead of time, and the table of token vectors has a fixed size.

Implement this class.

```python
class OnlineTextClassifier:
    def __init__(self, num_classes: int, vocab_size: int = 2**15,
                 embed_dim: int = 32, lr: float = 0.1, seed: int = 0): ...
    def predict(self, text: str) -> int:
        """Return the predicted class id."""
    def observe(self, text: str, label: int) -> float:
        """Learn from (text, label). Return the loss from before the update."""
```

The training driver calls `observe` once for every `(text, label)` pair.

The tests in this bank also call these methods. I added them so that the embeddings and the update can be checked.

```python
    def embed_token(self, token: str) -> list[float]: ...     # a copy
    def embed_document(self, text: str) -> list[float]: ...   # a copy
    def predict_proba(self, text: str) -> list[float]: ...
    def head_parameters(self) -> tuple[list[list[float]], list[float]]:
        """Copies of (W, b), where W[d][c] links dimension d to class c."""

def train_stream(stream, num_classes, report_every=1000, report=print,
                 **model_options) -> OnlineTextClassifier:
    """Train a new model in one pass and report the average loss so far."""
```

## Examples

**From the source:** The defaults are `vocab_size` $2^{15}$, `embed_dim` 32 and `lr` 0.1. The driver is below, and a longer version prints the average loss every 1000 steps.

```python
model = OnlineTextClassifier(num_classes=C)
for text, label in stream:
    model.observe(text, label)
```

**Mine:** The source gives no numeric input and output, so these are my own.

| Call, in order, on a new model | Result |
|---|---|
| `m = OnlineTextClassifier(3)`, then `m.predict("red apple")` | `0` |
| `m.observe("red apple", 1)` | $\ln 3 \approx 1.0986$ |
| `m.predict("red apple")` | `1` |
| `n = OnlineTextClassifier(2)`, then `n.observe("", 1)` | $\ln 2 \approx 0.6931$ |
| `n.head_parameters()[1]` | about `[-0.05, 0.05]` |
| `n.observe("", 1)` | $\ln(1 + e^{-0.1}) \approx 0.6444$ |

`train_stream` reports lines of the form `step 1000: avg loss 0.1234`.

## Constraints

The source shows no limits. These rules are my choices, and the tests check them.

- Use the Python standard library only.
- Memory must not grow with the number of records or of distinct tokens. There are at most `vocab_size` token vectors.
- A token is a maximal run of letters or digits, in any script, after lowercasing. The underscore separates tokens. A combining mark, such as a Devanagari vowel sign, is not a letter, so it also ends a token.
- `W` and `b` start at zero. Token vectors start as small random numbers that depend only on `seed` and the token.
- The same calls give the same results in a different Python process.
- The loss is the negative natural log of the probability of the true label. Large scores must not overflow.
- A text with no tokens has the all-zero document vector. It still counts as a record and still updates the model.
- `predict` returns the smallest class id on a tie. `predict` and `predict_proba` do not change the model.
- `observe` raises `ValueError` for a label that is not an `int` from 0 to `num_classes - 1`, and the model stays unchanged.
- The constructor raises `ValueError` if `num_classes < 2`, `vocab_size < 1`, `embed_dim < 1`, or `lr` is not positive and finite.
- `embed_token` raises `ValueError` if its argument is not exactly one token.
- `train_stream` raises `ValueError` if `report_every < 1`.

## Variants

All five come from the source. The class names and the small rules are mine.

1. **Own step size per number** (`PerWeightRateClassifier`): Use Adagrad. Each number's step is $\eta g / (\sqrt{S} + 10^{-8})$, where $S$ is the sum of its squared gradients so far.
2. **Rare words count more** (`RareWordWeightedClassifier`): Replace the plain average with a TF-IDF weighted average. Use running counts and $\mathrm{idf} = \ln\frac{1 + N}{1 + df} + 1$.
3. **Word pairs** (`WordPairClassifier`): Add each pair of neighboring tokens, looked up as `"a_b"`, to the features of a text.
4. **Several labels per record** (`MultiTagClassifier`): Use one independent sigmoid per class with binary cross-entropy. `observe` takes a collection of ids, and `predict` returns the ids with probability above 0.5.
5. **Growing label set** (`OpenLabelClassifier`): Labels are strings that appear during the stream. A new label adds a zero column to $W$ and a zero to $b$. The source says to mention this one and not to code it under time pressure.

## Follow-ups

- How does online updating differ from offline batch training?
- How do you handle vocabulary growth, unseen tokens and hash collisions?
- How do you evaluate the model without a held-out set?

## Assumptions

- **Passes:** Each record is seen once and is used at once. The source suggests this and does not confirm it.
- **Classes:** There are several classes, and their number is fixed and known. This is also a suggestion from the source.
- **Vocabulary:** Tokens are hashed into a fixed number of buckets, and unseen tokens need no special case. Colliding tokens share one vector.
- **Optimizer:** The base model uses plain SGD with a fixed learning rate.
- **Embedding size:** The default is 32, as in the source.
- **Tokenizer:** The source uses the pattern `[a-z0-9]+`. I keep letters and digits of every script, because the question does not limit the alphabet.
- **Order of gradients:** Every gradient of one step uses the values from before the step.
- **Repeated tokens:** A token that occurs $k$ times in $T$ tokens gets $k/T$ of the document gradient.
- **Word rarity counts:** $N$ and $df$ cover the records before the current one. $df$ counts a record once for each table bucket, however often the word repeats.
- **Multiple labels:** The loss is the sum over classes. A repeated id counts once, and a probability of exactly 0.5 is not predicted.
- **New labels:** A new label joins before the loss of its first record is computed. Ties go to the label seen first, and `predict` returns `None` before any label.
