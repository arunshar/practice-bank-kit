# a012: Top K frequent values with a streaming follow-up

**Kind:** coding | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** Software Engineer (new grad, experienced, and one L6 report) | **Level:** new grad and L6 are named, and the other report gives no level | **Round:** onsite coding, first round of a five-round virtual onsite, and an L6 virtual onsite (the bar raiser round or an unlabeled round after it, because the report's layout is unclear) | **Reported months:** Aug 2026, Sep 2026, Oct 2026 | **Difficulty:** medium | **Mentions:** 3

**Source:** a reported Amazon interview (Aug 2026, Sep 2026, Oct 2026). The full question page and two full reports were available.

## Problem

You get a list of values and a positive integer `k`. Find the `k` distinct values that occur most often in the list, and return them in any order.

Write `top_k_frequent(values, k)`. The base version uses integers. One report asked the same question about request IDs, which are strings that arrive in Amazon's incoming traffic.

New-grad candidates met this problem in a round that also held behavioral questions and a second coding problem about islands in a grid. Plan about 20 minutes for this one.

## Examples

These three examples come from the source.

| Input | k | Output |
|---|---|---|
| `[1, 1, 1, 2, 2, 3]` | 2 | `[1, 2]` |
| `a b a c b a d` | 2 | `a b` |
| `r1 r2 r1 r3 r2 r1 r4 r3 r3 r3` | 3 | `r3 r1 r2` |

These two examples are mine.

| Input | k | Output |
|---|---|---|
| `[7]` | 1 | `[7]` |
| `[9, 8, 9, 8, 7, 6]` | 3 | 9 and 8, plus either 7 or 6 |

## Constraints

- The integer version has $1 \le n \le 10^5$, where $n$ is the length of the list.
- The request ID version has $1 \le n \le 200{,}000$. Each ID is made of printable characters without whitespace.
- In both versions, $1 \le k \le$ the number of distinct values.
- The integer version asks for $O(n)$ time on average.

## Variants

1. **Compare selection strategies:** Before coding, describe three ways to pick the top `k` once you know how often each value occurs, and give the cost of each. The interviewer then names the one to write. The preparation notes suggest that you practice all three. The bank's names for the other two are `top_k_frequent_baseline(values, k)` and `top_k_frequent_small_k(values, k)`, where `k` is far below the number of distinct values.
2. **Request IDs as text:** The first line holds `n k` and the second line holds `n` IDs separated by spaces. Print the chosen IDs separated by spaces, in any order. The bank's name is `top_k_request_ids(text)`. This wording asks you to use a priority queue and to analyze time and space. In the interview itself, the L6 candidate and the interviewer stayed with pseudocode and complexity.
3. **Write the priority queue yourself:** In the bar raiser round of the same L6 loop, the candidate got a different simple problem and had to build the priority queue by hand. The candidate did not finish. The report does not describe that problem, so the bank adds the skill here as `SmallestFirst` with `push(item)`, `pop()`, `peek()` and `len()`.
4. **Fixed tie rule:** The source says to ask whether any `k` values are fine when counts tie. For the strict version, `top_k_frequent_ranked(values, k)` returns values by falling count, and the smaller value comes first on a tie. This exact rule is mine.

## Follow-ups

1. **Live stream:** Values now arrive without end, and a caller may ask for the current top `k` at any moment. Support `add(value)` and a top `k` query, and state what an update, a query and the storage cost when many values tie. The bank's name is `LiveTopK(k)` with `add(value)` and `top_k()`.
2. **Limited memory:** The stream has more distinct IDs than fit in memory. What can you still promise? The bank's names are `BoundedTopK(k, capacity)`, whose `top_k()` returns tuples `(value, low, high)`, and `CountEstimator(width, depth)` with `add(value)` and `estimate(value)`.
3. **Recent values only:** Report the top `k` over just the latest `size` values. The source mentions windowed counts only in passing, and the exact task is mine. The bank's name is `RecentTopK(k, size)` with `add(value)` and `top_k()`.
4. **Many machines:** One machine cannot take all the traffic. How do you find the global top `k`? This follow-up is mine.

## Assumptions

- **Ties:** Any choice is accepted when counts tie at the cut. Only `top_k_frequent_ranked` has a fixed rule.
- **Output order:** Any order is accepted for the batch versions. The stream versions return the highest count first, and tied values may come in any order.
- **Invalid `k`:** A `k` below 1, above the number of distinct values, or of a type other than int raises `ValueError`. A bool is also rejected. An empty list therefore raises `ValueError`. The request ID wording says to print at most `k` IDs, but its constraints never let `k` exceed the distinct count, so the same rule applies.
- **Too few values in a stream:** The stream versions return every value they hold when there are fewer than `k`, because an early query is normal. An empty stream returns an empty list.
- **Equality:** Values must be hashable, and two values are the same when Python says that they are equal. This means that `1`, `1.0` and `True` count as one value.
- **Comparison:** Only `top_k_frequent_ranked` and `SmallestFirst` need items that can be compared.
- **Text input:** `n` and `k` use the ten ASCII digits without a sign. Any whitespace separates tokens, so line breaks do not matter. An ID count other than `n` raises `ValueError`. The IDs `01` and `1` are different.
- **Empty priority queue:** `pop()` and `peek()` raise `IndexError` when nothing is held.
- **Recent values:** The latest `size` values include the newest one. A value leaves at the moment that `size` newer values have arrived after it.
- **Limited memory:** `low` and `high` enclose the true count, and `capacity` must be at least `k`.
- **Stream updates:** The live stream only adds values. Counts are exact unless the follow-up limits memory.
