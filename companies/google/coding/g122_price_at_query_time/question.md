# g122: Find the price in effect at each query time

**Metadata:** kind coding | topic binary search on index and on answer | roles SWE | level not stated | round phone screen (45 minutes) | reported Nov 2026 (last asked 2026-11-14) | mentions 1 | difficulty easy

**Source note:** This is a reported Google interview (Nov 2026). The page labels the frequency as a single report. The `TimeMap` variant starts from the answer in the meta bank (m083).

## Problem

A product's price changes over time. You get a list of pairs `(timestamp, price)`, sorted by timestamp. Each pair says that the product costs `price` from `timestamp` onward, until the next pair takes over. This list is the source of truth.

You also get a list of query timestamps. Each query asks what the product cost at that moment. Among the pairs that are not later than the query, the last one decides the price. A query that is earlier than the first pair has the answer `None`.

In the first part, the queries are sorted too. Write `prices_at_queries(changes, queries) -> list`, which returns one answer per query, in the order of the queries.

## Examples

Example 1 comes from the source. Examples 2 to 4 are mine.

**Example 1:**

```text
changes = [(0, "Price A"), (50, "Price B"), (500, "Price C")]
queries = [-10, 20, 50, 499, 600]
result  = [None, "Price A", "Price B", "Price B", "Price C"]
```

The query at 50 falls exactly on a change, so it takes the new price. The query at -10 comes before the first pair, so its answer is `None`.

| # | changes | queries | result | reason |
|---|---|---|---|---|
| 2 | `[(5, 10), (5, 12), (9, 15)]` | `[4, 5, 8, 9]` | `[None, 12, 12, 15]` | Two pairs share time 5, and the later pair in the list wins |
| 3 | `[]` | `[1, 2]` | `[None, None]` | No price was ever set |
| 4 | `[(0, 7)]` | `[3, 3]` | `[7, 7]` | A repeated query gets its own answer |

## Constraints

The source states no limits. These are practice limits.

- There are up to $10^5$ changes and up to $10^5$ queries.
- Timestamps are integers, and they can be negative.
- Checking every change for every query is too slow at this size.

## Variants

1. **A store with many keys (the source recommends this drill):** The source points to LC 981, where a read asks the same kind of question about one key. Write a class `TimeMap`. The method `set(key, value, timestamp)` records a value, and the timestamps of one key never go down. The method `get(key, timestamp)` returns the value of the latest write at or before `timestamp`, or `""` when there is none.

## Follow-ups

Follow-up 1 comes from the source. The others are mine.

1. The queries are no longer sorted. Write `prices_in_any_order(changes, queries)`. The answers must stay in the order of the queries. Then write `prices_in_any_order_batch(changes, queries)`, which gives the same result by a different method, and compare the costs of the two.
2. There are ten sorted queries and a billion changes. Which method do you pick?
3. A corrected price arrives late, for a time in the past. What changes?
4. There are millions of products, and the history does not fit in memory. How do you store it?

## Assumptions

- **Equal timestamps:** When two pairs share a timestamp, the later pair in the list wins. The source does not cover this case.
- **Empty input:** With no changes, every answer is `None`. With no queries, the result is `[]`.
- **Price type:** A price can be any value, such as a number or a string. A price of `None` would look the same as a missing price, so the input should not hold one. The code does not check this.
- **Bad order:** Changes that are not sorted raise `ValueError` in all three functions. Queries that are not sorted raise `ValueError` in `prices_at_queries` only.
- **Bad timestamps:** A timestamp that is not an integer raises `ValueError`, and this includes booleans and floats.
- **Limits:** The code does not enforce the practice limits on the list lengths.
- **Input stays unchanged:** No function changes its arguments.
- **`TimeMap`:** A second write at the same timestamp replaces the first. A write that is earlier than the last write of its key raises `ValueError` and changes nothing. Keys and values are strings, and the code does not check this. Since `""` is also a legal value, `get` cannot tell an empty value from a missing one.
