# p038: Weighted random choice of a load balancer IP

**Kind:** coding | **Topic:** binary search on index and on answer | **Roles:** SWE, Infra Eng | **Level:** not stated | **Round:** phone screen, 45 minutes | **Difficulty:** medium | **Reported:** Jul 2026 (last asked 13 Jul 2026) | **Frequency:** low | **Mentions:** 1

**Source:** a reported Apple interview (Jul 2026). The full question page was available, and it had no comments.

## Problem

A load balancer has a list of backend IP strings. It must choose one of them for each request that arrives.

**Part 1:** Write `pick_random(ips)`. It returns one entry of the list, and each of the $n$ positions has probability $1/n$.

**Part 2:** Each IP now also has a weight, which is a positive integer. Write `pick_weighted(ips, weights)`. It returns entry $i$ with probability `weights[i] / sum(weights)`.

Then write a class `WeightedPicker(ips, weights)` with a method `pick()`. It follows the same rule as Part 2, but the lists are given once and `pick()` is called for every request.

The source says that Part 2 is what the interviewer mainly tests.

In the practice files, every function and class also takes an optional last argument `rng`, a `random.Random` object. I added it so that a test can repeat its results. `pick_from_fraction` in Variants is the one exception, because it draws nothing itself.

## Examples

**Example 1 (source, Part 1):**

```
ips = ["10.0.0.1", "10.0.0.2", "10.0.0.3"]
Each IP comes back with probability 1/3.
```

**Example 2 (source, Part 2):**

```
ips     = ["10.0.0.1", "10.0.0.2", "10.0.0.3"]
weights = [1, 2, 7]
The IPs come back about 10%, 20% and 70% of the time.
```

**Example 3 (source, checks for a random function):**

```
pick_random(["a"])                 -> "a"
pick_weighted(["a"], [5])          -> "a"
pick_weighted(["a", "b"], [1, 1000]), 1,000 calls   -> "b" at least 990 times
WeightedPicker(["x", "y", "z"], [1, 2, 7]), 100,000 picks
                                   -> shares within 0.01 of 0.10, 0.20, 0.70
```

**Example 4 (mine, a repeated IP):**

```
ips     = ["a", "b", "a"]
weights = [1, 2, 5]
"a" comes back with probability 6/8, and "b" with probability 2/8.
```

## Constraints

- The two lists have the same nonzero length.
- Every weight is an integer of at least 1.
- The source gives no upper limit for the list length or for a weight. One of its follow-ups mentions a weight of $10^9$.

## Variants

**Variant A, country by population (source):** You get a list of countries and their populations. Return a random country with probability proportional to its population. The interviewer asks for $O(N)$ build time and $O(\log N)$ time per lookup. The practice class is `CountryPicker(countries, populations)` with `pick()`.

**Variant B, build Part 1 from a fraction (source idea, my function):** You only have `random.random()`, which returns a float in $[0, 1)$. The practice function is `pick_from_fraction(ips, fraction)`. It returns `ips[i]` for the $i$ with $i/n \le$ `fraction` $< (i+1)/n$.

The next three classes turn follow-ups 1 to 3 into code. The names and exact rules are mine.

**Variant C, changing weights:** `UpdatablePicker(ips, weights)` has `pick()` and `set_weight(index, weight)`. A weight of 0 switches an entry off.

**Variant D, float ratios:** `RatioPicker(ips, ratios)` has `pick()`. Entry $i$ has probability `ratios[i] / sum(ratios)`.

**Variant E, constant time picks:** `QuickPicker(ips, weights)` has `pick()`, and each pick must take $O(1)$ time.

**Variant examples (mine):**

```
CountryPicker(["A","B","C","D","E"], [0, 1, 0, 3, 0])
  -> "B" 25%, "D" 75%, the others never

pick_from_fraction(["a","b","c","d"], 0.2499) -> "a"
pick_from_fraction(["a","b","c","d"], 0.25)   -> "b"

UpdatablePicker(["10.0.0.1","10.0.0.2","10.0.0.3"], [1, 2, 7])
  after set_weight(2, 1) -> 25%, 50%, 25%
  after set_weight(1, 0) -> 50%, never, 50%

RatioPicker(["a","b"], [0.5, 1]) -> "a" 1/3, "b" 2/3
```

## Follow-ups

All five come from the source.

1. The weights change often. What do you change?
2. The weights are floating point traffic ratios. Does your method still work?
3. Each pick must take $O(1)$ time. How?
4. Why not put each IP in a list as many times as its weight and then pick uniformly?
5. A real load balancer also has health checks, sticky sessions and connection draining. How does your code fit in?

## Assumptions

- **Repeated IPs:** Each position counts on its own. In Part 1, an IP that is listed $k$ times has probability $k/n$. In Part 2, its weights add up.
- **IP format:** The strings are returned unchanged, and their format is not checked.
- **Independence:** Each call is independent of the calls before it. Two equal results in a row are allowed.
- **Bad lists:** Empty lists or lists of different lengths raise `ValueError`.
- **Bad weights:** A weight of 0, a negative weight, a bool or any other non-integer raises `ValueError` in Part 2 and in `QuickPicker`.
- **Zero values:** `CountryPicker` and `UpdatablePicker` accept 0, and such an entry is never returned. `CountryPicker` raises `ValueError` when every population is 0.
- **Everything switched off:** `UpdatablePicker.pick()` raises `RuntimeError` when every current weight is 0. The object works again after a weight becomes positive.
- **Bad index:** `set_weight` raises `ValueError` for a negative index, an index past the end or a non-integer, and it changes nothing.
- **Boundary of a fraction:** A fraction that is exactly $i/n$ belongs to entry $i$. The function uses ordinary float arithmetic, so a boundary such as $1/3$ depends on how the float is rounded. Values below 0, values of 1 or more, and NaN raise `ValueError`.
- **Ratios:** They are finite ints or floats above 0, and they need not add up to 1. The probability follows the stored float, so 0.1 means the double closest to one tenth.
- **Copied input:** A picker copies its lists, so later changes by the caller have no effect.
- **Threads:** One thread uses a picker at a time.
- **Security:** The choice does not have to be hard to predict, so the ordinary generator is enough.
