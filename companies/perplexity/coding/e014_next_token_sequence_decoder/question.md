# e014: Sequence decoder that keeps the best partial sequences

**Kind:** coding | **Topic:** ML coding from scratch | **Roles:** MLE, SWE | **Level:** not stated | **Round:** not stated (45 min) | **Difficulty:** untagged in the source, medium (my estimate) | **Reported month:** not shown | **Mentions:** 1

**Source:** a reported Perplexity interview (month not shown). Only a title, topic tags and a two-sentence summary were available. The summary says that the candidate finishes a partly written beam search, that the code calls a supplied `next_token_fn`, and that a beam size, a token limit and a stop token control the result. The starter code was not shown. The signatures, rules, examples, variants and follow-ups below are mine, and they follow the standard form of the problem.

## Problem

A language model writes text one token at a time. The model is hidden behind a supplied function `next_token_fn(sequence)`. It takes a list of token ids and returns pairs `(token, log_prob)`. Each pair names one token that can come next and gives its log probability.

The result type and this unfinished function are given. Fill in the body.

```python
class Hypothesis(NamedTuple):
    tokens: tuple[int, ...]   # generated tokens only
    log_prob: float           # sum of the log probabilities of those tokens
    score: float              # number used for ranking
    finished: bool            # True when the last token is the stop token

def beam_search(next_token_fn, start_tokens, beam_size, max_tokens, stop_token):
    beam = [Hypothesis((), 0.0, 0.0, False)]
    ...  # your code
```

The search must follow these rules:

1. The score of a sequence is the sum of the log probabilities of its generated tokens. The model sees `start_tokens` plus the generated tokens.
2. At each step, extend every unfinished sequence by every token that the model offers.
3. Then keep the `beam_size` sequences with the highest scores, chosen over all parents together.
4. A sequence that has produced `stop_token` is finished. It is never extended and its score stays the same, but it still competes with the longer sequences for the `beam_size` places.
5. Stop when every kept sequence is finished, or when `max_tokens` tokens have been generated.

Return all kept sequences, with the best score first. Here `score` equals `log_prob`.

## Examples

All of these are mine, because the source shows no examples. Token 0 is the stop token and `start_tokens` is empty. The tables list plain probabilities, and `next_token_fn` returns their natural logarithms. A dash means that the model does not offer the token.

Table A:

| Sequence | Token 0 | Token 1 | Token 2 |
|---|---|---|---|
| `[]` | - | 0.6 | 0.4 |
| `[1]` | 0.4 | 0.3 | 0.3 |
| `[2]` | 0.9 | 0.05 | 0.05 |

| `beam_size` | `max_tokens` | Result on table A, with the probability of each sequence |
|---|---|---|
| 1 | 2 | `(1, 0)` 0.24 finished |
| 2 | 2 | `(2, 0)` 0.36 finished, then `(1, 0)` 0.24 finished |
| 2 | 1 | `(1,)` 0.6 unfinished, then `(2,)` 0.4 unfinished |

Table B shows that a finished sequence can lose its place:

| Sequence | Token 0 | Token 1 | Token 2 |
|---|---|---|---|
| `[]` | 0.3 | 0.7 | - |
| `[1]` | 0.1 | 0.45 | 0.45 |

| `beam_size` | `max_tokens` | Result on table B |
|---|---|---|
| 2 | 1 | `(1,)` 0.7 unfinished, then `(0,)` 0.3 finished |
| 2 | 2 | `(1, 1)` 0.315 unfinished, then `(1, 2)` 0.315 unfinished |

## Constraints

- The source gives no limits. My working sizes are up to $10^5$ tokens offered per call, a beam size of up to 16, and up to a few thousand generated tokens.
- Every log probability is at most 0, and `-inf` marks a token that cannot come next.
- The model call is the expensive part, so do not ask for the same sequence twice in one run.

## Variants

The source names no variants. These four are mine, and each one covers a point that the summary leaves open.

1. **Finished sequences set aside:** Write `beam_search_separate_finished(next_token_fn, start_tokens, beam_size, max_tokens, stop_token, num_results)`. A finished sequence uses a place only in the step where it finishes, and after that it is safe. Return up to `num_results` finished sequences, best first. If nothing finished, return the best unfinished ones. Stop as soon as the answer can no longer change. On table B with beam size 2, `max_tokens` 2 and `num_results` 1, the result is `(0,)` with 0.3.
2. **Length normalization:** Write `beam_search_normalized(next_token_fn, start_tokens, beam_size, max_tokens, stop_token, alpha)`. It ranks by `log_prob / len(tokens) ** alpha`. Suppose `P(0) = P(1) = 0.5` at the start, and `P(0) = 0.9`, `P(1) = 0.1` after `[1]`. With beam size 2 and `max_tokens` 2, the plain version ranks `(0,)` first. With `alpha = 1`, `(1, 0)` comes first.
3. **The model returns probabilities:** Write `from_probabilities(probability_fn)`. It turns a function that returns `(token, probability)` pairs into a valid `next_token_fn`.
4. **The model returns raw logits:** Write `from_logits(logits_fn)`. The given function returns a list in which entry `t` is the logit of token `t`. The result is a valid `next_token_fn` that gives log softmax values. It must work for logits as large as 5000.

## Follow-ups

The source names no follow-ups. These are mine.

1. Does this method return the most probable sequence?
2. Why do you add log probabilities when you could multiply probabilities?
3. When can the search stop early, and how does length normalization change that test?
4. The model can score several sequences in one call. What changes?
5. How would you run one selection step on a GPU with a vocabulary of $10^5$ tokens?
6. How do you reuse the model's cached keys and values when the kept sequences change?
7. When would you choose sampling over this method, for example in an answer engine that streams text?
8. How would you support several stop tokens, or a stop string that covers several tokens?

## Assumptions

- **Return type of `next_token_fn`:** It returns pairs of a token and a log probability, in any order. It may leave out tokens that cannot come next. Variants 3 and 4 cover the other two likely types.
- **Stop token in the result:** The returned tokens include the stop token when it was produced, and they exclude `start_tokens`.
- **Finished sequences:** They keep competing for places in the base version. Variant 1 states the other common rule.
- **Number of results:** The base version returns every kept sequence, so at most `beam_size` of them. It returns fewer when fewer exist.
- **Finished and unfinished together:** The base ranking uses the score alone, and a finished sequence gets no bonus. Variant 1 returns unfinished sequences only when nothing finished.
- **Length:** `max_tokens` counts generated tokens. It includes the stop token and excludes `start_tokens`.
- **Length normalization:** The base version uses none. In variant 2, the normalized score decides both the cut at each step and the final order.
- **Ties:** When two scores are equal, the lexicographically smaller token tuple wins, both at the cut and in the final order. This holds between finished and unfinished sequences too. In variant 1, the search goes on when an unfinished sequence only ties with the last result, because it could still win on this rule.
- **Dead ends:** A token with log probability `-inf` is never used. An unfinished sequence with no possible extension disappears, so the result can be an empty list.
- **Stop token in `start_tokens`:** It is ordinary context there, and it does not end the search.
- **Model output:** The values need not sum to 1. A `ValueError` is raised for a positive value, a NaN, a negative or non-integer token, or a token that appears twice in one answer.
- **Parameters:** `beam_size`, `max_tokens` and `num_results` must be positive integers. Token ids must be non-negative integers. `alpha` must be a number from 0 to 1. Other values raise `ValueError`, and `True` and `False` do not count as numbers.
- **Model:** The function gives the same answer whenever it gets the same sequence.
