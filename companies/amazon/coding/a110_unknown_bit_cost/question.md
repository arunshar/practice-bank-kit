# a110: Minimum cost to resolve unknowns in a 0/1 string

**Kind:** coding | **Topic:** dynamic programming on 1-D arrays and grids | **Roles:** SWE | **Level:** not stated | **Round:** 40 minutes, stage not stated | **Reported:** month not stated | **Mentions:** 1 | **Difficulty:** medium

**Source:** a reported Amazon interview (month not stated). Only a two-line summary was available. It gives the characters, the two costs and the goal. The examples, limits, function names, variants and follow-ups below were written for this bank.

## Problem

A database field stores a string `text` made of three characters. `0` and `1` are known bits, and `!` marks a bit that was lost.

You must replace every `!` with `0` or `1`. You choose each replacement separately. The finished string then has a cost, which counts pairs of positions `i < j`:

- A pair with `0` at position `i` and `1` at position `j` costs `cost_01`. The source calls this price `x`.
- A pair with `1` at position `i` and `0` at position `j` costs `cost_10`. The source calls this price `y`.
- A pair of equal bits costs nothing.

The two positions do not need to be next to each other. Every such pair counts, so one bit can take part in many pairs.

Write these two functions:

- `total_cost(bits, cost_01, cost_10)` returns the cost of a finished string that holds only `0` and `1`.
- `min_total_cost(text, cost_01, cost_10)` returns the smallest cost over all ways to replace the unknown bits.

## Examples

All of these examples were written for this bank. The source shows none.

**Example 1:**

```text
text = "0!1!", cost_01 = 2, cost_10 = 3
answer = 6
```

| Finished string | Cost |
|---|---|
| `0010` | 7 |
| `0011` | 8 |
| `0110` | 10 |
| `0111` | 6 |

**Example 2:**

```text
text = "!01!", cost_01 = 1, cost_10 = 10
answer = 4
```

The best finished string is `0011`. It has four pairs of the first type and none of the second type.

**Example 3:**

```text
text = "!10!", cost_01 = 5, cost_10 = 1
answer = 4
```

The best finished string is `1100`.

**Example 4:**

```text
text = "!!!", cost_01 = 4, cost_10 = 7
answer = 0
```

Both `000` and `111` cost 0.

## Constraints

The source gives no limits. This bank uses these:

- `0 <= len(text) <= 10^5`
- `text` holds only `0`, `1` and `!`.
- `0 <= cost_01, cost_10 <= 10^9`, and both are integers.

## Variants

The source lists no variants. These two were written for this bank.

1. **Return the string:** Write `resolve_unknowns(text, cost_01, cost_10)`, which returns a finished string with the smallest cost. If several strings share that cost, return the one that comes first in dictionary order. For Example 4 the answer is `000`.
2. **Return a remainder:** Write `min_total_cost_mod(text, cost_01, cost_10, modulus)`, which returns the smallest true cost modulo `modulus`. For `text = "0011"`, `cost_01 = 10`, `cost_10 = 1` and `modulus = 7`, the smallest cost is 40 and the answer is 5.

## Follow-ups

The source lists no follow-ups. These are likely ones, written for this bank.

1. Can you choose each unknown bit by looking only at the known bits around it?
2. The same string is queried with many different cost pairs. How do you avoid repeating all the work?
3. Setting an unknown bit to `1` now has its own price, and the price differs by position. What changes?
4. Only neighboring positions count as pairs. What changes?
5. Which integer width do you need in C++ or Java?

## Assumptions

- **Pairs:** The source says "subsequence", so this bank counts every pair of positions `i < j`. The positions do not have to touch.
- **Costs:** Both costs are integers that are at least 0, and they may be equal or 0. Any other value raises `ValueError`, and so does a boolean.
- **Short strings:** An empty string and a string of length 1 cost 0, because they hold no pairs.
- **No unknown bits:** The answer is the cost of the string as given.
- **Bad characters:** Any character other than `0`, `1` and `!` raises `ValueError`. Digits from other scripts count as bad characters. `total_cost` also rejects `!`.
- **Ties:** `min_total_cost` needs no tie rule. `resolve_unknowns` returns the first string in dictionary order among all strings with the smallest cost.
- **Modulus:** The source does not mention one, so the base function returns the exact cost. In variant 2 the minimum is taken over true costs before the remainder. A modulus below 1 raises `ValueError`.
