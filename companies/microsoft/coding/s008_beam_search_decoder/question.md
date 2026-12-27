# s008: Greedy and beam search decoding for a language model stub

**Kind:** coding | **Topic:** ML coding from scratch | **Roles:** MLE | **Level:** not stated | **Round:** onsite coding and phone screen (60 min) | **Reported month:** Sep 2026 | **Mentions:** 2 | **Difficulty:** hard

**Source:** a reported Microsoft interview (Sep 2026). The two tasks, the phone-screen version and the length question come from the source. The source shows no examples, so every example and every signature except `next_token_logits` is mine.

## Problem

A language model writes text one token at a time. The network is a stub, so you only write the decoding logic. You receive a function `next_token_logits(prefix: list[int]) -> list[float]`. Despite its name, it returns log probabilities. The entry at index `t` is the log probability that token `t` comes next after `prefix`.

**Part 1, greedy decoding:** Write `greedy_decode(next_token_logits, eos_token, max_length, prompt=())`. At each step, append the most likely next token. Stop after the end-of-sequence token (EOS) or when `max_length` tokens have been generated. Return the generated tokens.

**Part 2, beam search with width K:** Write `beam_search(next_token_logits, eos_token, beam_width, max_length, prompt=())`. It follows these rules:

1. Keep at most `K = beam_width` sequences. The score of a sequence is the sum of the log probabilities of its generated tokens.
2. At each step, score every pair of an active sequence and a next token. Then keep the best `K` over all of these pairs together.
3. A sequence that has emitted EOS is finished. It is never extended and its score is frozen, but it still competes with the longer sequences for the `K` places.
4. Stop when every kept sequence has finished, or when `max_length` tokens have been generated.
5. Return all surviving sequences, ranked by score with the best first. Each one is a `Beam(tokens, log_prob, score, finished)`, and here `score` equals `log_prob`.

The interviewer said that `K` is fixed when decoding starts, so the width never changes during a run.

## Examples

All of these are mine. The token ids are 0 (EOS), 1 and 2. The tables list plain probabilities, and the function returns their natural logarithms. Probability 0 becomes `-inf`.

Table A:

| Prefix | Token 0 | Token 1 | Token 2 |
|---|---|---|---|
| `[]` | 0 | 0.6 | 0.4 |
| `[1]` | 0.4 | 0.3 | 0.3 |
| `[2]` | 0.9 | 0.05 | 0.05 |

| Call on table A | `max_length` | Result, with the probability of each sequence |
|---|---|---|
| `greedy_decode` | 2 | `[1, 0]` |
| `greedy_decode` | 1 | `[1]` |
| `beam_search`, K = 1 | 2 | `(1, 0)` 0.24 finished |
| `beam_search`, K = 2 | 2 | `(2, 0)` 0.36 finished, then `(1, 0)` 0.24 finished |
| `beam_search`, K = 2 | 1 | `(1,)` 0.6 unfinished, then `(2,)` 0.4 unfinished |

Table B shows that a finished sequence can lose its place:

| Prefix | Token 0 | Token 1 | Token 2 |
|---|---|---|---|
| `[]` | 0.3 | 0.7 | 0 |
| `[1]` | 0.1 | 0.45 | 0.45 |

| Call on table B | `max_length` | Result |
|---|---|---|
| `beam_search`, K = 2 | 1 | `(1,)` 0.7 unfinished, then `(0,)` 0.3 finished |
| `beam_search`, K = 2 | 2 | `(1, 1)` 0.315 unfinished, then `(1, 2)` 0.315 unfinished |

## Constraints

- The source gives no limits. My working sizes are a vocabulary of up to $10^5$ ids, a width of up to 16 and a length of up to a few thousand tokens.
- Every log probability is at most 0, and `-inf` marks a token that cannot come next.
- The model call is the expensive part. You may treat it as constant time, but do not ask for the same prefix twice.

## Variants

1. **Phone-screen version (from the source):** The function now returns the next-step probabilities, and the answer must also include the probability of the whole sentence. Write `greedy_decode_with_probability(next_token_probs, eos_token, max_length, prompt=())` and `beam_search_with_probability(next_token_probs, eos_token, beam_width, max_length, prompt=())`. They return one `Sentence(tokens, probability, log_prob, finished)` and a ranked list of them. On table A with `max_length` 2, greedy gives `(1, 0)` with 0.24. Width 2 gives `(2, 0)` with 0.36 and then `(1, 0)` with 0.24.
2. **Length normalization (from the source, usually only discussed):** Write `beam_search_normalized(next_token_logits, eos_token, beam_width, max_length, alpha=0.7, prompt=())`. It ranks by `log_prob / len(tokens) ** alpha`. Suppose `P(0) = P(1) = 0.5` at the start, and `P(0) = 0.9`, `P(1) = 0.1` after `[1]`. With width 2 and `max_length` 2, the plain version ranks `(0,)` first. With `alpha = 1`, `(1, 0)` comes first.
3. **Shared model calls (the idea is from the source, the signature is mine):** Write `call_once_per_prefix(next_token_logits)`. It returns a function with the same results that calls the model at most once for each distinct prefix, even when a greedy run and a beam run share it.

In the phone screen, a resume discussion and several behavioral questions can come first. That leaves less time for the code. The source also says that s007, the stop-sequence question, often comes up in the same interview loop.

## Follow-ups

The first three come from the source. The others are mine.

1. Longer sentences collect lower probability. How do you correct for that, and what does the correction change?
2. Why do you add log scores when you could multiply probabilities?
3. Can your search ask the model for the same prefix twice?
4. Does beam search return the most probable sequence?
5. How would you run one step on a GPU with a vocabulary of $10^5$ tokens?
6. How do you reuse the model's cached keys and values when the kept sequences change?
7. When would you choose sampling over beam search?

## Assumptions

- **Returned tokens:** The result includes EOS when it was emitted, and it excludes the prompt. The source leaves both points open.
- **Length:** `max_length` counts generated tokens. It includes EOS and excludes the prompt.
- **Ties:** Greedy takes the smaller token id. Beam search prefers the lexicographically smaller token tuple, both at the cut and in the final order. This holds between finished and unfinished sequences too.
- **Finished and unfinished together:** The final ranking uses the score alone. A finished sequence gets no bonus.
- **Dead ends:** An extension with log probability `-inf` is never kept. An active sequence with no possible extension disappears, so the beam result can be an empty list. Greedy returns the tokens that it has so far.
- **EOS in the prompt:** It is ordinary context there, and it does not end the run.
- **Normalized version:** The normalized score decides both the cut at each step and the final order.
- **Sentence probability:** It covers the generated tokens only, including EOS, given the prompt. It can round to 0.0 for a long sentence, so the result also carries `log_prob`.
- **Rows:** A row need not sum to 1. A `ValueError` is raised for a positive log probability, a probability outside 0 to 1, a NaN, or a change of row length.
- **Parameters:** `beam_width` and `max_length` must be positive integers. EOS and the prompt tokens must be valid ids, and negative ids are rejected. `alpha` must be a number from 0 to 1. Other values raise `ValueError`, and `True` and `False` do not count as numbers.
- **Model:** The function returns the same row whenever it gets the same prefix.
