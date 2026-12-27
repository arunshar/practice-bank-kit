# m070: Dot product of run-length encoded vectors

**Metadata:** kind coding | topic two pointers and sliding window | difficulty medium (bank estimate) | roles not stated | level not stated | round not stated | reported month not stated | mentions 1

**Source:** a reported Meta interview (month not stated). Only two titles were available. One title asks for an efficient data structure for this dot product, and the other names an encoded vector with its dot product. The statement, examples, limits, variants and follow-ups below are my reconstruction of the standard problem.

## Problem

A long vector often repeats the same value many times in a row. Such a vector can be stored as a list of runs. Each run is a pair `(count, value)`, which says that `value` appears `count` times in a row. For example, `[1, 1, 1, 2, 2, 3]` is stored as `[(3, 1), (2, 2), (1, 3)]`.

You receive two vectors of the same length in this form. Return their dot product, which is the sum of the products of the entries at matching positions. The full vectors may be far too long to fit in memory.

Write `dot_product_runs(first, second)`. The two run lists may split at different positions and may hold different numbers of runs.

## Examples

All of these examples are mine, because the source shows none.

| `first` | `second` | Result | Reason |
|---|---|---|---|
| `[(3, 1), (2, 2), (1, 3)]` | `[(2, 4), (3, 5), (1, 0)]` | 33 | The products are 4, 4, 5, 10, 10 and 0. |
| `[(2, 0), (3, 7)]` | `[(4, 1), (1, -1)]` | 7 | The products are 0, 0, 7, 7 and -7. |
| `[(2, 3), (2, 3)]` | `[(4, 5)]` | 60 | Neighboring runs may hold the same value. |
| `[(1000000000000, 2)]` | `[(999999999999, 3), (1, -5)]` | 5999999999984 | The vectors have $10^{12}$ entries. |
| `[]` | `[]` | 0 | Both vectors are empty. |
| `[(3, 1)]` | `[(2, 1)]` | `ValueError` | The lengths are 3 and 2. |

## Constraints

The source gives no limits. I use these working limits:

- Each list holds up to $10^5$ runs.
- One count may be as large as $10^{12}$.
- Values are integers and may be negative or zero.

## Variants

The titles support the first variant. The other three are mine.

1. **Encoded vector class:** Write `RunLengthVector(values)`, which encodes a plain list of integers. It offers `runs()`, `length()` and `dot(other)`. Add `RunLengthVector.from_runs(runs)` for data that is already encoded. For `[1, 1, 1, 2, 2, 3]`, `runs()` returns `[(3, 1), (2, 2), (1, 3)]`.
2. **One plain vector:** Write `dot_product_with_list(runs, values)`, where only the first vector is encoded. For `[(3, 1), (2, 2), (1, 3)]` and `[4, 4, 5, 5, 5, 0]`, the result is 33.
3. **Encoded product:** Write `elementwise_product_runs(first, second)`, which returns the products by position as runs. Neighboring output runs must hold different values. The first example gives `[(2, 4), (1, 5), (2, 10), (1, 0)]`.
4. **One large vector, many small queries:** One vector has very many runs and is reused. Each query vector has only a few runs. Add `range_sum(start, stop)` and `dot_with_few_runs(runs)` to the class, and make each query much cheaper than reading the large vector again. For `[1, 1, 1, 2, 2, 3]`, `range_sum(1, 5)` returns 6.

## Follow-ups

All five are mine.

1. When does this encoding cost more than a plain list?
2. How would you handle vectors that are mostly zeros?
3. What could go wrong with number sizes in C++ or Java, and with floating-point values?
4. The runs arrive as two streams that do not fit in memory. What changes?
5. How would you split the work across several machines?

## Assumptions

- **Pair order:** A run is `(count, value)`, with the count first.
- **Run lists:** The runs must be in a list or a tuple. Anything else, such as a generator, raises `ValueError`.
- **Different lengths:** Vectors of different lengths raise `ValueError`. The source does not settle this point, so confirm it first.
- **Zero-length runs:** A count must be an integer of 1 or more. A zero or negative count raises `ValueError`.
- **Equal neighbors:** Input runs that touch may hold the same value. The class and `elementwise_product_runs` merge them in their output.
- **Empty vectors:** An empty run list is a vector of length 0. Two empty vectors have the dot product 0.
- **Values:** Values are integers, so every result is exact. Floats, booleans and other types raise `ValueError`.
- **Range rule:** `range_sum(start, stop)` includes `start` and excludes `stop`. It needs `0 <= start <= stop <= length()` and raises `ValueError` otherwise, so a negative index never counts from the end. When `start == stop`, the result is 0.
- **Argument to `dot`:** It must be another `RunLengthVector`. Anything else raises `ValueError`.
- **Immutability:** A `RunLengthVector` does not change after it is built, and changing the list from `runs()` does not affect it.
