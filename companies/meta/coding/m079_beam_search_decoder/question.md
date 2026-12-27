# m079: Implement beam search

**Metadata:** kind coding | topic attention and Transformers | difficulty medium (my estimate) | roles not stated | level not stated | round not stated | reported month not stated | mentions 1

**Source:** a reported Meta interview (month not stated). Only the title was available. The statement, signatures, examples, variants and follow-ups below are mine, and they follow the standard form of the problem.

## Problem

A language model writes text one token at a time. You receive it as a function `next_log_probs(prefix)`. The function takes a tuple of token ids and returns a list with one log probability for each token id in the vocabulary. The entry at index `t` scores token `t` as the next token.

Write `beam_search(next_log_probs, end_token, beam_width, max_length, prompt=())`. It must follow these rules:

1. Start from one empty generated sequence with total 0. The function sees `prompt` plus the generated tokens.
2. At each step, extend every live sequence by every possible token. The total of a sequence is the sum of the log probabilities of its generated tokens.
3. Keep only the `beam_width` extensions with the highest totals.
4. A kept sequence that ends in `end_token` is finished, and it is never extended again. The other kept sequences stay live.
5. No sequence may have more than `max_length` generated tokens.

Return the finished sequence with the highest total. The result is a `Hypothesis(tokens, log_prob, score, finished)`. For this function `score` equals `log_prob`.

## Examples

All of these are mine, because the source shows no examples. The token ids are 0 (end), 1 and 2, and the table lists plain probabilities. The function returns their natural logarithms, and probability 0 becomes `-inf`.

| Prefix | Token 0 | Token 1 | Token 2 |
|---|---|---|---|
| `()` | 0 | 0.6 | 0.4 |
| `(1,)` | 0.4 | 0.3 | 0.3 |
| `(2,)` | 0.9 | 0.05 | 0.05 |

| `beam_width` | `max_length` | Tokens | Probability | Finished | Reason |
|---|---|---|---|---|---|
| 1 | 2 | `(1, 0)` | 0.24 | yes | Only `(1,)` survives the first step. |
| 2 | 2 | `(2, 0)` | 0.36 | yes | Both first tokens survive, and 0.4 × 0.9 beats 0.6 × 0.4. |
| 2 | 1 | `(1,)` | 0.6 | no | Nothing finished within one token. |

## Constraints

- The source gives no limits. My working sizes are a vocabulary of up to $10^5$ ids, a beam width of up to 16 and a length of up to a few thousand tokens.
- Every log probability is at most 0, and `-inf` marks a token that cannot come next.
- The call to `next_log_probs` is the expensive part, so do not run the search to `max_length` when the live sequences are already too weak to win.

## Variants

1. **Length normalization:** Write `beam_search_normalized(next_log_probs, end_token, beam_width, max_length, alpha, prompt=())`. It ranks results by `log_prob / len(tokens) ** alpha`, where `len(tokens)` counts the end token. Suppose `P(0) = P(1) = 0.5` at the start, and `P(0) = 0.9`, `P(1) = 0.1` after `(1,)`. With width 2 and `max_length` 3, the plain version returns `(0,)`. The version with `alpha = 1` returns `(1, 0)`.
2. **Top n results:** Write `beam_search_top_n(next_log_probs, end_token, beam_width, max_length, n, prompt=())`. It returns up to `n` finished sequences, best first. On the main example with width 2, `max_length` 2 and `n = 2`, it returns `(2, 0)` and then `(1, 0)`.
3. **Batched model:** Write `beam_search_batched(next_log_probs_batch, end_token, beam_width, max_length, prompt=())`. The function now takes a list of prefixes and returns one row for each. Call it at most once per generated position. The result must equal the result of `beam_search`.

## Follow-ups

1. Does this method return the most probable sequence? When is it certain to do so?
2. Why do we add log probabilities when we could multiply probabilities?
3. When may the search stop before `max_length`, and how does length normalization change that test?
4. How would you run the selection step on a GPU with a vocabulary of $10^5$ tokens?
5. How do you reuse the model's cached keys and values when the kept sequences change?
6. When would you prefer sampling to this method?
7. The kept sequences are often near copies of each other. What can you do about that?

## Assumptions

- **Slots:** A sequence that finishes uses one of the `beam_width` places in the step where it finishes. It uses no place in later steps, so up to `beam_width` live sequences can remain again after the next step.
- **Ties:** When two totals or scores are equal, the lexicographically smaller token tuple wins. This rule covers both the cut at each step and the final choice.
- **Nothing finished:** `beam_search`, `beam_search_batched` and `beam_search_normalized` return the best kept sequence of exactly `max_length` tokens with `finished=False`. `beam_search_top_n` returns an empty list.
- **Finished comes first:** Any finished sequence is preferred to an unfinished one, even if the unfinished one has a higher score.
- **Dead ends:** An extension with log probability `-inf` is never kept. If no live sequence can be extended and nothing finished, the result is `None`.
- **Length:** `max_length` counts generated tokens. It includes the end token and excludes the prompt. The returned tokens also exclude the prompt.
- **End token in the prompt:** It is ordinary context there, and it does not end the search.
- **Rows:** A row need not sum to 1. A `ValueError` is raised for a positive value, a NaN, a change of row length, or a wrong number of rows in the batched version.
- **Parameters:** `beam_width`, `max_length` and `n` must be positive integers. `end_token` and the prompt tokens must be valid ids, and negative ids are rejected. `alpha` must be a number from 0 to 1. Other values raise `ValueError`, and `True` and `False` do not count as numbers.
- **Model:** The function returns the same row whenever it gets the same prefix.
