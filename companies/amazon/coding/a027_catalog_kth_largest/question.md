# a027: Catalog top-K and kth-largest selection

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** Software Engineer | **Level:** not stated | **Round:** phone screen and onsite coding, 30 minutes | **Reported month:** Aug 2026 | **Difficulty:** medium | **Frequency:** low | **Mentions:** 2

**Source:** a reported Amazon interview (Aug 2026). The question page was read in full, but it is a short summary. It gives no examples, no size limits and no function signatures, so all of those below are mine.

## Problem

You have a product catalog, and each product has one numeric value such as a price. Return the `k`th-largest value in the catalog.

Write `kth_largest(values, k)`. The rank counts from 1, so `k = 1` asks for the largest value.

The prompt is vague on purpose. The interviewer may mean a rank by value, a rank over values that keep arriving, or a rank by how often a value occurs. Ask which one is wanted before you code. Give both the running time and the memory that your code keeps, because the memory cost is part of the evaluation.

## Examples

The source shows no examples. All of these are mine.

| values | k | Result |
|---|---|---|
| `[12, 45, 7, 45, 30]` | 1 | 45 |
| `[12, 45, 7, 45, 30]` | 2 | 45 |
| `[12, 45, 7, 45, 30]` | 3 | 30 |
| `[-5, -1, -9]` | 3 | -9 |
| `[8]` | 1 | 8 |

## Constraints

The source gives no limits. These are mine.

- $1 \le n \le 10^5$, where $n$ is the number of values.
- $1 \le k \le n$.
- Values are integers or floats, and they can be negative.
- The list is not sorted, and it can hold duplicates.

## Variants

The first three variants come from the source. The last two are mine.

1. **Offline rank by value (LC 215):** This is the base problem above. Start with the simplest correct version, `kth_largest_baseline(values, k)`, and then write `kth_largest(values, k)`.
2. **Values that keep arriving (LC 703):** Write `KthLargestStream(k, initial=())`. Its `add(value)` records one value and returns the `k`th largest so far. Its `current()` returns the same answer without adding anything. Handle duplicates, and handle a `k` that is larger than the number of values seen so far.
   - With `k = 3` and initial values `[40, 10]`, `current()` returns `None`.
   - Adding `25, 25, 5, 60, 50` then returns `10, 25, 25, 25, 40`.
3. **Rank by frequency (LC 347):** Write `top_k_frequent(values, k)`, which returns the `k` distinct values that occur most often. For `[5, 3, 5, 9, 3, 5]` and `k = 2`, the answer holds 5 and 3. Entry a012 covers this version in depth.
4. **Rank among distinct values:** Write `kth_largest_distinct(values, k)`, where equal values share one rank. For `[12, 45, 7, 45, 30]` and `k = 2`, the answer is 30.
5. **Return the products:** Write `top_k_products(products, k)`, where each product is a pair `(product_id, score)`. Return the IDs of the `k` best products, best first. For `[("tent", 120), ("lamp", 35), ("stove", 120), ("rope", 18)]` and `k = 3`, the answer is `["stove", "tent", "lamp"]`.

## Follow-ups

The first three follow-ups come from the source. The last two are mine.

1. **Heap:** Can you improve the first version with a heap?
2. **Streaming:** How does the code change when products arrive one at a time and the answer is needed after each one?
3. **Memory:** Can you lower the memory use? The bank splits this into three cases:
   - The values arrive through an iterator that can be read only once. `kth_largest` must accept this input, and it should not store all of it.
   - You own the list and may reorder it. Write `kth_largest_in_place(values, k)`, which keeps only a constant number of extra values.
   - The catalog is on disk and can be read many times, and even `k` values do not fit in memory. Write `kth_largest_reread(read_values, k)` for integers, where each call to `read_values()` starts a new pass over the same values.
4. **Many machines:** The catalog is split across many machines. How do you find the global `k`th largest?
5. **Changes and removals:** Prices now change, and products leave the catalog. What breaks in the streaming version?

## Assumptions

- **Scope:** The base problem is the rank by value, because the source calls it the main variant.
- **Duplicates:** Equal values each take their own rank. Only `kth_largest_distinct` merges them.
- **Invalid `k`:** A `k` below 1, a `k` that is not an int, or a bool raises `ValueError`. Every batch function also raises `ValueError` when `k` is above the number of items it can rank. That number is the distinct count for `kth_largest_distinct` and `top_k_frequent`. An empty input therefore raises `ValueError`.
- **Too few values in a stream:** `add` and `current` return `None` until `k` values have arrived, because an early query is normal there.
- **Not a number:** A NaN has no rank, so every function that ranks by value raises `ValueError` for it. A rejected `add` leaves the stream unchanged. Infinity is allowed.
- **Input changes:** Only `kth_largest_in_place` may reorder its input. It keeps the same values in the list, and it checks everything before it moves anything.
- **Frequency ties:** Any choice is accepted when counts tie at the cut, and the result may be in any order.
- **Product ties:** The smaller product ID comes first when scores are equal, both inside the result and at the cut. IDs can be compared with each other. Each pair counts once, and the code does not check for repeated IDs.
- **Rereading:** Every pass gives the same values, and all of them are ints. A float or a bool raises `ValueError`.
