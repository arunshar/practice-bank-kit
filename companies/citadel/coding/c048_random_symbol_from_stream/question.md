# c048: Uniform random symbol from a stream of unknown length

**Kind:** coding | **Topic:** probability and statistics | **Roles:** SWE | **Level:** intern | **Round:** phone screen, second follow-up | **Reported month:** Nov 2026 | **Mentions:** 1

**Source:** a reported Citadel interview (Nov 2026). The full page of that phone screen names this step only by a heading, and its panel was closed. The report places this question as the second follow-up of a phone screen about a set of ticker symbols. The first step is c049, and the first follow-up adds weights (see c009). All that is known about the second follow-up is that the symbols arrive as a stream. The full statement below is a standard completion written for this bank.

The intern level comes from the onsite form that shares the same summary. The phone form does not state a level of its own.

## Problem

Ticker symbols arrive one at a time. You do not know how many will come, and you cannot go back to a symbol after it has passed. At any moment someone may ask for one random symbol. Each arrival so far must then have exactly the same chance of being the answer.

Build a class `SymbolSampler(rng)` with these members:

- `add(symbol)` records the next arrival.
- `current()` returns the chosen symbol. After $n$ arrivals, each of the $n$ arrivals must be the chosen one with chance exactly $1/n$. It raises `ValueError` when nothing has arrived.
- `seen` is a property that holds the number of arrivals so far.

Also write `random_symbol(stream, rng)`. It reads any iterable once, from start to end, and returns one arrival chosen with equal chances.

The argument `rng` is an optional `random.Random` object. Take all randomness from its `randrange` or `randint` method. The tests can then try every possible outcome and check the chances exactly.

## Examples

The source shows no examples. All of these were written for this bank.

**Example 1:** The arrivals are A, B and C.

| After this call | `seen` | Chance of each answer from `current()` |
|---|---|---|
| `add("A")` | 1 | A 1 |
| `add("B")` | 2 | A 1/2, B 1/2 |
| `add("C")` | 3 | A 1/3, B 1/3, C 1/3 |

**Example 2:** The arrivals are A, B and A. The chances are A 2/3 and B 1/3, because two of the three arrivals are A.

**Example 3:** `random_symbol(["XYZ"])` returns `"XYZ"`. The call `random_symbol([])` raises `ValueError`, and so does `current()` on a new sampler.

## Constraints

- The source gives no limits. This bank plans for streams that are far too long to store.
- The number of symbols you store must not grow with the length of the stream, so you may not save every arrival. A plain integer counter is allowed.
- Each `add` must take constant time, when one random draw and one integer operation count as one step.
- The chances must be exact, not approximate.

## Variants

The source shows no variants of the stream step. It does not say whether one symbol or several are kept, so variant 1 covers the second reading. It also does not say whether the stream keeps the weights of the step before, so variant 2 covers that reading. Both variants were written for this bank.

1. **Keep a group of symbols:** Build `SymbolGroupSampler(group_size, rng)` with `add(symbol)`, `current()` and `seen`. `current()` returns a list of `group_size` different arrivals, and every group of that size must have the same chance. When fewer symbols have arrived, it returns all of them. For the arrivals A, B, C, D and a group size of 2, each of the six pairs has chance 1/6.
2. **Weighted arrivals:** Build `WeightedSymbolSampler(rng)` with `add(symbol, weight)`, `current()` and `total_weight`. The weight could be a trade size. The chance of each arrival is its weight divided by the total weight so far. For A with weight 2, B with weight 1 and C with weight 3, the chances are 2/6, 1/6 and 3/6.

## Follow-ups

The source shows nothing that comes after the stream step. These were written for this bank, and the tests cover the first one.

1. Two machines each read a different part of the feed, and each runs a `SymbolSampler`. Write `merge_samplers(left, right, rng)`. It returns a new `SymbolSampler` that behaves as if one sampler had read both parts. The two inputs stay unchanged.
2. How do you prove that the chances are equal?
3. Random numbers are expensive. Can you make far fewer random draws than one per arrival?
4. How would you merge two group samplers?
5. How would you pick uniformly from only the last $W$ arrivals?
6. How would you give each different symbol the same chance, however often it repeats?
7. How do you keep a group of several symbols when the arrivals have weights?
8. How do you test that a random function is correct?
9. The earlier steps of this phone screen let you remove a ticker. Can your stream solution support removal too, and still keep very little memory?

## Assumptions

- **One or many:** The base problem keeps one symbol. Keeping several is variant 1.
- **Weighted or not:** The source does not say. The base problem gives every arrival the same chance, and variant 2 uses weights.
- **Removals:** The stream only adds arrivals. Follow-up 9 covers removal.
- **Repeated symbols:** Chances belong to arrivals. A symbol that arrives twice has twice the chance.
- **Asking twice:** `current()` makes no new choice. Two calls with no `add` between them return the same answer.
- **Answers over time:** Each answer has the right chances on its own. Answers at different times may depend on each other.
- **Empty stream:** `SymbolSampler.current()`, `WeightedSymbolSampler.current()` and `random_symbol` raise `ValueError`. `SymbolGroupSampler.current()` returns an empty list.
- **Symbol values:** Any object is a valid symbol, and that includes an empty string and `None`.
- **Group order:** The order inside the returned list has no meaning. The list is a copy, so changing it does not affect the sampler.
- **Group size:** It must be an integer of at least 1. Anything else, including a `bool`, raises `ValueError`.
- **Weights:** A weight must be an integer of at least 1. Zero, negative, `bool` and non-integer weights raise `ValueError`, and the sampler stays as it was.
- **Merging:** An empty sampler adds nothing to a merge. Two empty samplers give an empty sampler. The two inputs must use independent random draws.
- **Default randomness:** When `rng` is missing, each sampler creates its own `random.Random()`.
