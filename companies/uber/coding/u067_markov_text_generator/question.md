# u067: Generate text with a Markov model

**Kind:** coding | **Topic:** ML coding from scratch | **Roles:** MLE, Applied Scientist | **Level:** not given | **Round:** onsite ML coding | **Difficulty:** untagged | **Reported:** month not given (the trend guide is from Nov 2026) | **Mentions:** 1 as a floor

**Source:** a trend guide about reported Uber interviews (Nov 2026). Only a short phrase was available. The guide names text generation with a Markov model as one example of the MLE onsite ML coding round. That round as a whole had 3 mentions in the six months before May 2026 and none from May to October 2026. The full statement below is my reconstruction of the standard form, and so are the signatures, examples, limits, variants and follow-ups.

## Problem

Write a small text generator that learns from example text. The text arrives as a list of tokens, and a token can be a word or a character.

A Markov model of order `k` assumes that the next token depends only on the last `k` tokens. Those `k` tokens are called the state. In training, the model learns how often each token came right after each state. In generation, it starts from a seed and draws one new token at a time. A token that followed the current state twice as often as another must be twice as likely to be drawn.

Build a class `MarkovModel`:

- `MarkovModel(order)` creates a model that has seen no data. `order` is `k`.
- `train(tokens)` learns from one sequence. It can be called many times, also after text was generated, and the data adds up.
- `next_counts(state)` returns a dict from each follower of `state` to the number of times it followed.
- `token_for_ticket(state, ticket)` returns the follower that owns the integer `ticket`. It makes the random step testable. The followers are taken in the order in which training first showed them after this state. The first one owns as many integers from 0 as its count, the second one owns the next integers, and so on.
- `generate(seed, max_new_tokens, rng)` returns the seed followed by at most `max_new_tokens` new tokens. It stops early when the current state has no follower. `rng` is an optional `random.Random`, so that a run can be repeated.

## Examples

All examples are mine, because the source gives none.

Examples 1 and 2 use order 1 and the tokens `the cat sat on the mat the cat ran`.

**Example 1:** counts

| State | next_counts |
|---|---|
| the | cat: 2, mat: 1 |
| cat | sat: 1, ran: 1 |
| ran | empty |

**Example 2:** For the state `the`, tickets 0 and 1 belong to `cat`, and ticket 2 belongs to `mat`. Ticket 3 is an error.

**Example 3:** Use order 2 and the characters of `abcabd`. The state `ab` has the followers c: 1 and d: 1. The state `ca` has the follower b: 1. The state `bd` has none.

**Example 4:** Use order 1 and the characters of `abcd`. From the seed `a`, a limit of 10 gives `a b c d`, because `d` has no follower. A limit of 2 gives `a b c`. A limit of 0 gives `a`.

## Constraints

- 1 <= order <= 10
- At most 10^6 training tokens in total
- 0 <= max_new_tokens <= 10^6
- A token is any hashable value.

## Variants

1. **Temperature:** Add a `temperature` argument to `generate`, and add `next_probabilities(state, temperature)`. A follower with count `c` gets a probability proportional to `c ** (1 / temperature)`. A temperature of 1 is the base problem. **Example 5:** The counts cat: 2 and mat: 1 give 2/3 and 1/3 at temperature 1. They give 0.8 and 0.2 at temperature 0.5.
2. **Score held-out text:** Add `perplexity(tokens, alpha)`. Let `V` be the number of different tokens seen in training. The probability of token `t` after state `s` is `(count(s, t) + alpha) / (count(s) + alpha * (V + 1))`. The extra slot stands for all unseen tokens. The perplexity is `exp` of the mean of `-ln(probability)` over all tokens that have a full state before them. Here `0 <= alpha <= 10^6`. **Example 6:** Train order 1 on `a b a b` and score `a b a`. With `alpha = 1`, the two probabilities are 3/5 and 2/4, so the perplexity is about 1.826. With `alpha = 0`, it is 1.
3. **No early stop:** Write `FallbackMarkovModel(order)` with `train`, `next_counts` and `generate`. For each new token, it uses the longest ending of the current text that has at most `order` tokens and at least one follower. The empty ending counts too, and every training token is a follower of it. The seed may have any length. **Example 7:** Train order 2 on `a b c`. The context `b c` has no follower, and neither does `c`. The model then uses the empty ending, so a, b and c are equally likely.

## Follow-ups

1. The training text arrives as a stream, and generation runs at the same time. What changes?
2. The training text does not fit on one machine. How do you train?
3. How do you choose the order `k`, and what goes wrong when it is large?
4. How do you evaluate the generator?
5. How should the model learn where a sentence starts and ends?
6. How does this compare with a neural language model?

## Assumptions

- **Tokens:** The caller splits the text. The model compares tokens by equality only, so case and punctuation matter. Python treats `1`, `1.0` and `True` as equal, so they are one token. A string passed as `tokens` is read character by character.
- **State:** A state is a sequence of exactly `order` tokens. Any other length raises `ValueError`.
- **Separate sequences:** No state spans two `train` calls. A sequence of `order` tokens or fewer adds no follower.
- **Seed:** The seed needs at least `order` tokens, and a shorter seed raises `ValueError`. Only its last `order` tokens matter for the first draw, but the output holds the whole seed.
- **Limit:** `max_new_tokens` counts new tokens only, without the seed.
- **Dead end:** A state that training never showed, or showed only at the end of a sequence, has no follower. Generation then stops without an error.
- **Randomness:** The same model, seed and generator state give the same output. The exact output for one `random.Random` seed is not part of the contract.
- **Tickets:** The tickets of a state run from 0 to the sum of its counts minus 1. Any other ticket raises `ValueError`.
- **Bad input:** An `order` that is not an integer of at least 1 raises `ValueError`. So does a `max_new_tokens` that is not an integer of at least 0. A boolean is not accepted as a number.
- **Temperature:** It must be finite and greater than 0. An integer too large for a float counts as not finite.
- **Perplexity:** The result is infinite when some probability is zero or 0/0. The input must have more than `order` tokens, and `alpha` must be finite and at least 0. Otherwise the call raises `ValueError`.
